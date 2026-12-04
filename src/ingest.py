"""Ingest raw CSVs from data/raw/.

Reads every source, normalises column names (lower-case, stripped), and
reports row counts + the columns found, so a missing or renamed file fails
loudly instead of silently loading nothing.
"""
from pathlib import Path

import pandas as pd

from config import RAW_DIR

SOURCES = {
    "customers": RAW_DIR / "customers.csv",
    "orders": RAW_DIR / "orders.csv",
    "payments": RAW_DIR / "payments.csv",
}

# Primary key per source — used later for uniqueness checks.
PRIMARY_KEYS = {"customers": "customer_id", "orders": "order_id", "payments": "payment_id"}


def ingest(source: str | None = None) -> dict[str, pd.DataFrame]:
    """Read one source (or all) as string-typed frames; typing is fixed in transform."""
    wanted = [source] if source else list(SOURCES)
    frames: dict[str, pd.DataFrame] = {}
    for name in wanted:
        path = SOURCES[name]
        if not path.exists():
            raise FileNotFoundError(
                f"{name}: {path} not found — run `python src/generate_data.py` first.")
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        df.columns = [c.strip().lower() for c in df.columns]
        frames[name] = df
        print(f"ingest: {name}: {len(df):,} rows, columns={list(df.columns)}")
    return frames


def main() -> None:
    frames = ingest()
    for name, df in frames.items():
        print(f"{name}: {len(df):,} rows x {len(df.columns)} cols")


if __name__ == "__main__":
    main()
