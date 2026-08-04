# Demand Forecasting & Inventory Planning

> **End-to-end analytics project using SQL Server, Python, Pandas, and Prophet to turn historical retail sales into SKU-level demand forecasts.**

[![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python)](https://www.python.org/)
[![SQL Server](https://img.shields.io/badge/SQL%20Server-Data%20Source-red?logo=microsoftsqlserver)](https://www.microsoft.com/sql-server)
[![Prophet](https://img.shields.io/badge/Forecasting-Prophet-orange)](https://facebook.github.io/prophet/)
[![Pandas](https://img.shields.io/badge/Analysis-Pandas-150458?logo=pandas)](https://pandas.pydata.org/)

## Business Problem

Retail businesses need reliable demand estimates to balance inventory availability against excess stock. This project explores historical transaction data and builds a repeatable workflow for identifying high-volume SKUs and forecasting their future demand.

The analysis is designed to support decisions such as:

- Which products should receive closer inventory monitoring?
- Which SKUs show declining or seasonal demand?
- What demand pattern should planners expect in the forecast horizon?
- Where can historical demand trends inform replenishment planning?

## Solution Overview

```text
Historical Retail Sales
        |
        v
   SQL Server / Local File
        |
        v
Python + Pandas
        |
        +--> Data validation & cleaning
        |
        +--> Daily SKU aggregation
        |
        +--> SKU selection by sales volume
        |
        +--> Trend & seasonality analysis
        |
        v
Baseline + Prophet
        |
        +--> Holdout evaluation
        |       +--> MAE
        |       +--> RMSE
        |       +--> MAPE
        |
        v
Future Forecast + Prediction Interval
        |
        v
Inventory Planning Decisions
```

## Dataset

The project works with retail order-line data containing fields such as:

| Field | Description |
|---|---|
| `InvoiceNo` | Transaction/invoice identifier |
| `StockCode` | Product/SKU identifier |
| `Description` | Product description |
| `Quantity` | Units sold |
| `InvoiceDate` | Transaction date |
| `UnitPrice` | Unit selling price |
| `CustomerID` | Customer identifier where available |
| `Country` | Customer geography |

The notebook currently processes **8,444 order-line records across 9 columns** in the SQL Server extract.

## Analytical Approach

### 1. Data ingestion

Sales data can be loaded from SQL Server or a local CSV/Excel file. Database and file-system details are kept outside the source code through environment variables.

### 2. Data preparation

The workflow:

- Converts transaction dates to datetime format.
- Removes negative quantities representing returns/cancellations from the forecasting dataset.
- Creates a continuous daily demand series.
- Aggregates quantity at **date + SKU** level.
- Requires a minimum amount of SKU history before forecasting.
- Selects the highest-volume eligible SKU for the automated pipeline.

### 3. Exploratory analysis

The analysis examines sales behavior over time to identify:

- Overall demand trends.
- Weekly/seasonal fluctuations.
- High-volume products.
- Potentially declining products.

### 4. Forecasting and model evaluation

The production-style pipeline in `forecasting_pipeline.py` compares a **seasonal-naive baseline** with **Prophet** using a final 30-day holdout period. It reports:

- **MAE** — average absolute forecast error.
- **RMSE** — penalizes larger forecast errors more heavily.
- **MAPE** — percentage-based error where actual demand is non-zero.

Prophet is then retrained on the full available history to produce a 30-day future forecast with a prediction interval.

## Current Analysis Findings

The original notebook identified these top SKUs by sales volume:

`23343`, `20713`, `23131`, `23084`, `23231`

For the detailed analysis of SKU **23343**, the notebook indicates:

- **Declining demand trend:** historical demand shows an overall downward movement.
- **Seasonality:** recurring fluctuations are visible across the time series.
- **Forecast implication:** the model continues the declining pattern while retaining seasonal variation.

These findings can help inventory teams investigate whether declining demand is driven by product lifecycle, changing customer preferences, seasonality, or other commercial factors before adjusting replenishment decisions.

> Model accuracy should be judged from the generated holdout metrics rather than from visual fit alone. The repository now includes an evaluation pipeline so future model changes can be compared consistently.

## Business Recommendations

Based on the current analysis, a business could:

1. **Monitor declining SKUs** more closely to avoid unnecessary inventory accumulation.
2. **Incorporate seasonality into replenishment planning** rather than relying only on average historical demand.
3. **Prioritize high-volume SKUs** for more frequent forecast refreshes.
4. **Combine forecasts with inventory metrics** such as safety stock, lead time, and reorder points before making purchasing decisions.
5. **Investigate the cause of persistent declines** before discontinuing or reducing stock of a product.

> **Important:** A forecast should support inventory decisions, not replace business judgment. Lead time, current stock, promotions, supplier constraints, and service-level targets should also be considered.

## Tech Stack

- **Python** — data preparation and forecasting workflow
- **Pandas / NumPy** — data manipulation and metrics
- **SQL Server** — source data storage
- **SQLAlchemy / PyPyODBC** — database connectivity
- **Prophet** — time-series forecasting
- **Matplotlib** — visualization
- **Jupyter Notebook** — exploratory analysis and documentation

## Repository Structure

```text
Demand-forecasting-project/
│
├── demand_forecasting.ipynb   # Original exploratory analysis and forecasting notebook
├── forecasting_pipeline.py    # Reproducible pipeline with baseline + model evaluation
├── insertdata.py              # Excel-to-SQL Server ingestion utility
├── requirements.txt           # Python dependencies
├── .gitignore                 # Local data, credentials and generated files
└── README.md                  # Project documentation
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/anamikavyada/Demand-forecasting-project.git
cd Demand-forecasting-project
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

macOS/Linux:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the reproducible forecasting pipeline

Place a local dataset at `data/OnlineRetailNew.xlsx`, or point the pipeline to another CSV/Excel file using `ORDERS_FILE`.

Windows PowerShell:

```powershell
$env:ORDERS_FILE="data/OnlineRetailNew.xlsx"
python forecasting_pipeline.py
```

The pipeline writes model metrics, holdout predictions, daily demand, future forecasts, and a forecast chart to `outputs/`.

### 5. Run the exploratory notebook

```bash
jupyter notebook demand_forecasting.ipynb
```

## Loading Data into SQL Server

`insertdata.py` is an optional utility for loading an Excel workbook into SQL Server. Local machine paths and database names are **not hard-coded**.

Set the following environment variables before running it:

```text
SQL_SERVER=your-server
SQL_DATABASE=your-database
SQL_TABLE=Orders
EXCEL_FILE_PATH=data/OnlineRetailNew.xlsx
```

Then run:

```bash
python insertdata.py
```

### Data privacy

The repository intentionally does **not** include the source Excel workbook, database credentials, or local machine-specific paths. Keep real datasets and credentials outside version control.

## What This Project Demonstrates

This project showcases an analytics workflow beyond simply training a forecasting model:

- SQL-based data ingestion.
- Data quality and preprocessing.
- SKU-level aggregation.
- Exploratory data analysis.
- Time-series modeling.
- Baseline model comparison.
- Holdout-based model evaluation.
- Trend and seasonality interpretation.
- Translating model output into inventory-planning recommendations.

## Future Enhancements

Potential next steps include:

- Forecast all eligible high-volume SKUs automatically.
- Add forecast accuracy monitoring over time.
- Incorporate promotions, holidays, and price changes as model features.
- Add safety-stock and reorder-point calculations.
- Add inventory-on-hand and supplier lead-time data.
- Publish the results through a Power BI inventory-planning dashboard.

---

### Author

**Anamika Yadav**  
Data Analyst | Power BI | SQL | Python | Data Analytics

[GitHub](https://github.com/anamikavyada)
