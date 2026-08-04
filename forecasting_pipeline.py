"""End-to-end demand forecasting pipeline.

This script is designed for portfolio/demo use. It can read a local CSV/Excel file
or, with the optional SQL configuration, read Orders from SQL Server.

The pipeline:
1. cleans transactions and removes returns
2. identifies the top SKU by historical quantity
3. aggregates demand to a daily time series
4. compares a naive baseline with Prophet
5. reports MAE, RMSE and MAPE on a holdout period
6. creates a future forecast and saves results/plots

No credentials are stored in source code.
"""

from __future__ import annotations

import os
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from prophet import Prophet


OUTPUT_DIR = Path("outputs")
OUTPUT_DIR.mkdir(exist_ok=True)


def load_orders(file_path: str | None = None) -> pd.DataFrame:
    """Load transaction data from CSV/XLSX.

    Expected columns: Quantity, InvoiceDate, StockCode.
    """
    path = file_path or os.getenv("ORDERS_FILE", "data/OnlineRetailNew.xlsx")
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(
            f"Input file not found: {source}. Set ORDERS_FILE to your local dataset."
        )

    if source.suffix.lower() == ".csv":
        return pd.read_csv(source)
    if source.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(source)
    raise ValueError("Supported input formats are CSV and Excel.")


def prepare_daily_demand(df: pd.DataFrame) -> pd.DataFrame:
    """Clean transactions and aggregate positive demand by day and SKU."""
    required = {"Quantity", "InvoiceDate", "StockCode"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    clean = df.copy()
    clean["InvoiceDate"] = pd.to_datetime(clean["InvoiceDate"], errors="coerce")
    clean["Quantity"] = pd.to_numeric(clean["Quantity"], errors="coerce")
    clean = clean.dropna(subset=["InvoiceDate", "Quantity", "StockCode"])
    clean = clean[clean["Quantity"] > 0]

    daily = (
        clean.assign(date=clean["InvoiceDate"].dt.normalize())
        .groupby(["date", "StockCode"], as_index=False)["Quantity"]
        .sum()
    )
    return daily


def select_top_sku(daily: pd.DataFrame) -> str:
    """Select the highest-volume SKU with at least 3 selling days."""
    eligible = (
        daily.groupby("StockCode")
        .agg(total_quantity=("Quantity", "sum"), selling_days=("date", "nunique"))
        .query("selling_days >= 3")
        .sort_values("total_quantity", ascending=False)
    )
    if eligible.empty:
        raise ValueError("No SKU has enough history for forecasting.")
    return str(eligible.index[0])


def make_series(daily: pd.DataFrame, sku: str) -> pd.DataFrame:
    """Create a continuous daily series for one SKU."""
    series = daily.loc[daily["StockCode"].astype(str) == sku, ["date", "Quantity"]]
    series = series.groupby("date", as_index=False)["Quantity"].sum()
    series = series.rename(columns={"date": "ds", "Quantity": "y"})
    series = series.set_index("ds").asfreq("D").fillna(0).reset_index()
    return series


def mae(actual: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.mean(np.abs(actual - predicted)))


def rmse(actual: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.sqrt(np.mean((actual - predicted) ** 2)))


def mape(actual: np.ndarray, predicted: np.ndarray) -> float:
    mask = actual != 0
    if not mask.any():
        return float("nan")
    return float(np.mean(np.abs((actual[mask] - predicted[mask]) / actual[mask])) * 100)


def evaluate(series: pd.DataFrame, test_days: int = 30) -> tuple[pd.DataFrame, dict]:
    """Evaluate naive and Prophet forecasts on the final test_days."""
    if len(series) <= test_days + 30:
        raise ValueError("Not enough observations for a 30-day holdout evaluation.")

    train = series.iloc[:-test_days].copy()
    test = series.iloc[-test_days:].copy()

    # Seasonal naive baseline: same day-of-week as the previous week.
    baseline = train.set_index("ds")["y"].reindex(test["ds"] - pd.Timedelta(days=7))
    baseline = baseline.fillna(train["y"].mean()).to_numpy()

    model = Prophet(weekly_seasonality=True, daily_seasonality=False, yearly_seasonality=False)
    model.fit(train)
    prophet_pred = model.predict(test[["ds"]])["yhat"].to_numpy()

    metrics = {
        "naive_mae": mae(test["y"].to_numpy(), baseline),
        "naive_rmse": rmse(test["y"].to_numpy(), baseline),
        "naive_mape": mape(test["y"].to_numpy(), baseline),
        "prophet_mae": mae(test["y"].to_numpy(), prophet_pred),
        "prophet_rmse": rmse(test["y"].to_numpy(), prophet_pred),
        "prophet_mape": mape(test["y"].to_numpy(), prophet_pred),
    }

    predictions = test.copy()
    predictions["naive"] = baseline
    predictions["prophet"] = prophet_pred
    return predictions, metrics


def forecast_future(series: pd.DataFrame, periods: int = 30) -> pd.DataFrame:
    """Fit Prophet on the full series and forecast future demand."""
    model = Prophet(weekly_seasonality=True, daily_seasonality=False, yearly_seasonality=False)
    model.fit(series)
    future = model.make_future_dataframe(periods=periods, freq="D")
    forecast = model.predict(future)
    return forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]].tail(periods)


def save_outputs(series: pd.DataFrame, predictions: pd.DataFrame, future: pd.DataFrame, sku: str, metrics: dict) -> None:
    """Save portfolio-ready CSV outputs and charts."""
    series.to_csv(OUTPUT_DIR / f"daily_demand_{sku}.csv", index=False)
    predictions.to_csv(OUTPUT_DIR / f"holdout_predictions_{sku}.csv", index=False)
    future.to_csv(OUTPUT_DIR / f"forecast_{sku}.csv", index=False)
    pd.DataFrame([metrics]).to_csv(OUTPUT_DIR / f"model_metrics_{sku}.csv", index=False)

    plt.figure(figsize=(12, 5))
    plt.plot(series["ds"], series["y"], label="Actual demand")
    plt.plot(future["ds"], future["yhat"], label="Forecast")
    plt.fill_between(future["ds"], future["yhat_lower"], future["yhat_upper"], alpha=0.2, label="Prediction interval")
    plt.title(f"Demand Forecast — SKU {sku}")
    plt.xlabel("Date")
    plt.ylabel("Units")
    plt.legend()
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / f"forecast_{sku}.png", dpi=150)
    plt.close()


def main() -> None:
    orders = load_orders()
    daily = prepare_daily_demand(orders)
    sku = select_top_sku(daily)
    series = make_series(daily, sku)
    predictions, metrics = evaluate(series)
    future = forecast_future(series)
    save_outputs(series, predictions, future, sku, metrics)

    print(f"Selected SKU: {sku}")
    print(pd.Series(metrics).round(2).to_string())
    print(f"Outputs saved to: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
