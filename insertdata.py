"""Load an Excel workbook into SQL Server.

This utility is intentionally environment-agnostic: connection details and the
input file are supplied through environment variables rather than hard-coded
local machine paths.
"""

import os
from pathlib import Path

import pandas as pd
import pypyodbc
from sqlalchemy import create_engine
from sqlalchemy.engine import URL


SERVER_NAME = os.getenv("SQL_SERVER", "localhost")
DATABASE_NAME = os.getenv("SQL_DATABASE", "D2C_SupplyChain")
TABLE_NAME = os.getenv("SQL_TABLE", "Orders")
EXCEL_FILE_PATH = Path(os.getenv("EXCEL_FILE_PATH", "data/OnlineRetailNew.xlsx"))


def create_sql_engine():
    """Create a trusted-connection SQL Server engine."""
    connection_string = (
        "DRIVER={SQL Server};"
        f"SERVER={SERVER_NAME};"
        f"DATABASE={DATABASE_NAME};"
        "Trusted_Connection=yes;"
    )
    connection_url = URL.create(
        "mssql+pyodbc",
        query={"odbc_connect": connection_string},
    )
    return create_engine(connection_url, module=pypyodbc)


def load_workbook_to_sql() -> None:
    """Append every worksheet from the workbook to the target SQL table."""
    if not EXCEL_FILE_PATH.exists():
        raise FileNotFoundError(
            f"Input workbook not found: {EXCEL_FILE_PATH}. "
            "Set EXCEL_FILE_PATH to the correct local file."
        )

    engine = create_sql_engine()
    workbook = pd.read_excel(EXCEL_FILE_PATH, sheet_name=None)

    total_rows = 0
    for sheet_name, data in workbook.items():
        print(f"Loading worksheet: {sheet_name} ({len(data):,} rows)")
        data.to_sql(TABLE_NAME, engine, if_exists="append", index=False)
        total_rows += len(data)

    print(f"Loaded {total_rows:,} rows into {DATABASE_NAME}.{TABLE_NAME}.")


if __name__ == "__main__":
    load_workbook_to_sql()
