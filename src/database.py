"""MySQL connection helpers plus a one-command setup:  python -m src.database"""
import re
import sys
from decimal import Decimal
from pathlib import Path

import mysql.connector
import pandas as pd

from src import config, data_cleaning

INSERT_ORDER = ["customers", "products", "categories", "payment_methods", "locations"]


def get_connection(use_db: bool = True):
    config.require_credentials()
    params = dict(config.DB_CONFIG)
    if use_db:
        params["database"] = config.DB_NAME
    return mysql.connector.connect(**params)


def split_statements(path) -> list:
    """Split a .sql file into statements (files contain no semicolons inside strings/comments)."""
    text = re.sub(r"--[^\n]*", "", Path(path).read_text(encoding="utf-8"))
    return [s.strip() for s in text.split(";") if s.strip()]


def execute_script(path) -> None:
    conn = get_connection(use_db=False)
    try:
        cur = conn.cursor()
        for stmt in split_statements(path):
            cur.execute(stmt)
        conn.commit()
    finally:
        conn.close()


def query_df(sql: str, params=None) -> pd.DataFrame:
    """Run a SELECT and return a DataFrame (Decimal columns converted to float)."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        rows, cols = cur.fetchall(), [c[0] for c in cur.description]
    finally:
        conn.close()
    df = pd.DataFrame(rows, columns=cols)
    for c in df.columns:
        if len(df) and df[c].dtype == object and isinstance(df[c].iloc[0], Decimal):
            df[c] = df[c].astype(float)
    return df


def _insert(cur, table: str, frame: pd.DataFrame, batch: int = 2000) -> None:
    frame = frame.copy()
    if "visit_date" in frame:
        frame["visit_date"] = frame["visit_date"].dt.date
    cols = list(frame.columns)
    sql = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(['%s'] * len(cols))})"
    rows = frame.astype(object).values.tolist()
    for i in range(0, len(rows), batch):
        cur.executemany(sql, rows[i:i + batch])


def load_data(clean_df: pd.DataFrame) -> None:
    dims = data_cleaning.build_dimensions(clean_df)
    conn = get_connection()
    try:
        cur = conn.cursor()
        for table in INSERT_ORDER:
            _insert(cur, table, dims[table])
        _insert(cur, "sessions", clean_df)
        conn.commit()
    finally:
        conn.close()


def setup_database() -> None:
    raw = data_cleaning.load_raw()
    report = data_cleaning.validate(raw)
    print("Data check:", report)
    if report["missing_values"] or report["duplicate_rows"]:
        print("Warning: missing values/duplicates found; duplicates are dropped by clean().")
    clean_df = data_cleaning.clean(raw)
    print("Creating schema ...")
    execute_script(config.SQL_DIR / "schema.sql")
    print(f"Loading {len(clean_df):,} sessions ...")
    load_data(clean_df)
    print("Creating views ...")
    execute_script(config.SQL_DIR / "views.sql")
    check = query_df("SELECT COUNT(*) AS orders, ROUND(SUM(revenue), 2) AS revenue FROM orders").iloc[0]
    expected = clean_df.loc[clean_df["purchased"] == 1, "revenue"].sum()
    ok = int(check["orders"]) == int(clean_df["purchased"].sum()) and abs(float(check["revenue"]) - expected) < 0.05
    print(f"Orders view: {int(check['orders']):,} orders, revenue {float(check['revenue']):,.2f} -> {'OK' if ok else 'MISMATCH'}")
    if not ok:
        sys.exit(1)


def test_connection() -> None:
    conn = get_connection(use_db=False)
    print("Connected to MySQL server version:", conn.get_server_info())
    conn.close()


if __name__ == "__main__":
    test_connection() if "--check" in sys.argv else setup_database()
