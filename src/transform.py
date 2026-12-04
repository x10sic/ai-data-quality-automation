"""Transform: clean the raw frames into analysis-ready tables.

Rules (each rejected row is kept in a *_rejected frame with a reason, so
nothing is silently dropped):
- drop exact duplicates, keep the first row per primary key
- parse dates (mixed formats), drop unparseable / future dates
- quantity must be 1-50, unit_price / amount must be > 0
- standardise text: lower-case emails, title-case regions/categories
- orders get a computed line_total = quantity * unit_price
"""
import pandas as pd

PK = {"customers": "customer_id", "orders": "order_id", "payments": "payment_id"}


def _reject(df: pd.DataFrame, mask: pd.Series, reason: str, rejected: list) -> pd.DataFrame:
    if mask.any():
        bad = df.loc[mask].copy()
        bad["reject_reason"] = reason
        rejected.append(bad)
    return df.loc[~mask]


def _parse_dates(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, errors="coerce", format="mixed", dayfirst=True)


def transform_customers(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rejected: list[pd.DataFrame] = []
    out = df.copy()
    out = out.drop_duplicates().drop_duplicates(subset=["customer_id"], keep="first")
    out["email"] = out["email"].astype(str).str.strip().str.lower()
    out["region"] = out["region"].astype(str).str.strip().str.title()
    out["signup_date"] = _parse_dates(out["signup_date"])
    out = _reject(out, out["signup_date"].isna(), "unparseable_signup_date", rejected)
    out = _reject(out, out["signup_date"] > pd.Timestamp.today(), "future_signup_date", rejected)
    out = _reject(out, out["email"].str.strip() == "", "missing_email", rejected)
    out["signup_date"] = out["signup_date"].dt.date
    rej = pd.concat(rejected) if rejected else pd.DataFrame()
    return out.reset_index(drop=True), rej


def transform_orders(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rejected: list[pd.DataFrame] = []
    out = df.copy()
    out = out.drop_duplicates().drop_duplicates(subset=["order_id"], keep="first")
    out["quantity"] = pd.to_numeric(out["quantity"], errors="coerce")
    out["unit_price"] = pd.to_numeric(out["unit_price"], errors="coerce")
    out["order_date"] = _parse_dates(out["order_date"])
    out["category"] = out["category"].astype(str).str.strip().str.title()
    out = _reject(out, out["order_date"].isna(), "unparseable_order_date", rejected)
    out = _reject(out, out["order_date"] > pd.Timestamp.today(), "future_order_date", rejected)
    out = _reject(out, out["quantity"].isna() | (out["quantity"] <= 0) | (out["quantity"] > 50),
                  "invalid_quantity", rejected)
    out = _reject(out, out["unit_price"].isna() | (out["unit_price"] <= 0)
                  | (out["unit_price"] > 200000),
                  "invalid_unit_price", rejected)
    out["line_total"] = (out["quantity"] * out["unit_price"]).round(2)
    out["order_date"] = out["order_date"].dt.date
    rej = pd.concat(rejected) if rejected else pd.DataFrame()
    return out.reset_index(drop=True), rej


def transform_payments(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rejected: list[pd.DataFrame] = []
    out = df.copy()
    out = out.drop_duplicates().drop_duplicates(subset=["payment_id"], keep="first")
    out["amount"] = pd.to_numeric(out["amount"], errors="coerce")
    out["payment_date"] = _parse_dates(out["payment_date"])
    out["method"] = out["method"].astype(str).str.strip()
    out = _reject(out, out["payment_date"].isna(), "unparseable_payment_date", rejected)
    out = _reject(out, out["payment_date"] > pd.Timestamp.today(), "future_payment_date", rejected)
    out = _reject(out, out["amount"].isna() | (out["amount"] <= 0)
                  | (out["amount"] > 1000000), "invalid_amount", rejected)
    out = _reject(out, out["method"] == "", "missing_method", rejected)
    out["payment_date"] = out["payment_date"].dt.date
    rej = pd.concat(rejected) if rejected else pd.DataFrame()
    return out.reset_index(drop=True), rej


TRANSFORMERS = {"customers": transform_customers, "orders": transform_orders,
                "payments": transform_payments}


def transform_all(frames: dict[str, pd.DataFrame]
                  ) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    clean, rejected = {}, {}
    for name, df in frames.items():
        clean[name], rejected[name] = TRANSFORMERS[name](df)
        print(f"transform: {name}: {len(df):,} in -> {len(clean[name]):,} clean, "
              f"{len(rejected[name]):,} rejected")
    return clean, rejected
