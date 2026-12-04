"""Load clean tables into Postgres (when DATABASE_URL is set) or SQLite.

SQLite is the default fallback, so the demo runs anywhere with zero setup:
`data/processed/autodq.db`. Tables: customers, orders, payments (clean),
dq_scores, anomalies. Postgres uses the same table names.
"""
import sqlite3

import pandas as pd

from config import DATABASE_URL, PROCESSED_DIR, SQLITE_PATH


def _to_sqlite(clean: dict[str, pd.DataFrame], scores: pd.DataFrame,
               anomalies: pd.DataFrame) -> str:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(SQLITE_PATH)
    for name, df in clean.items():
        df.to_sql(name, conn, if_exists="replace", index=False)
    scores.to_sql("dq_scores", conn, if_exists="replace", index=False)
    anomalies.to_sql("anomalies", conn, if_exists="replace", index=False)
    conn.close()
    return f"sqlite:///{SQLITE_PATH}"


def _to_postgres(clean: dict[str, pd.DataFrame], scores: pd.DataFrame,
                 anomalies: pd.DataFrame) -> str:
    import psycopg2
    from psycopg2 import sql

    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()
    for name, df in clean.items():
        cols = ", ".join(sql.Identifier(c).as_string(conn) for c in df.columns)
        cur.execute(sql.SQL("DROP TABLE IF EXISTS {}").format(sql.Identifier(name)))
        # Keep it simple and portable: create all columns as TEXT, then let
        # the dashboard / Power BI cast. Numeric work happens in pandas.
        cur.execute(sql.SQL("CREATE TABLE {} ({})").format(
            sql.Identifier(name),
            sql.SQL(", ".join(f'"{c}" TEXT' for c in df.columns))))
        for row in df.astype(str).itertuples(index=False, name=None):
            cur.execute(sql.SQL("INSERT INTO {} VALUES ({})").format(
                sql.Identifier(name),
                sql.SQL(", ".join(["%s"] * len(row)))), row)
    for table, df in (("dq_scores", scores), ("anomalies", anomalies)):
        cur.execute(sql.SQL("DROP TABLE IF EXISTS {}").format(sql.Identifier(table)))
        cur.execute(sql.SQL("CREATE TABLE {} ({})").format(
            sql.Identifier(table),
            sql.SQL(", ".join(f'"{c}" TEXT' for c in df.columns))))
        for row in df.astype(str).itertuples(index=False, name=None):
            cur.execute(sql.SQL("INSERT INTO {} VALUES ({})").format(
                sql.Identifier(table),
                sql.SQL(", ".join(["%s"] * len(row)))), row)
    conn.commit()
    cur.close()
    conn.close()
    return "postgres (DATABASE_URL)"


def load(clean: dict[str, pd.DataFrame], scores: pd.DataFrame,
         anomalies: pd.DataFrame) -> str:
    if DATABASE_URL:
        target = _to_postgres(clean, scores, anomalies)
    else:
        target = _to_sqlite(clean, scores, anomalies)
    for name, df in clean.items():
        print(f"load: {name}: {len(df):,} rows -> {target}")
    print(f"load: dq_scores {len(scores)} rows, anomalies {len(anomalies)} rows -> {target}")
    return target
