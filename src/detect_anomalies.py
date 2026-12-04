"""Anomaly detection: rule-based checks + z-score / IQR outliers.

No heavy ML dependency. Each anomaly is one row with: source, record id,
type, severity, and a plain-English detail — the GenAI layer turns these
into a stakeholder summary.
"""
import numpy as np
import pandas as pd


def _zscore_outliers(series: pd.Series, threshold: float = 3.0) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce")
    mean, std = s.mean(), s.std()
    if not std or pd.isna(std):
        return pd.Series(False, index=s.index)
    return (s - mean).abs() / std > threshold


def _iqr_outliers(series: pd.Series, k: float = 1.5) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce")
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    if not iqr or pd.isna(iqr):
        return pd.Series(False, index=s.index)
    return (s < q1 - k * iqr) | (s > q3 + k * iqr)


def detect_anomalies(clean: dict[str, pd.DataFrame],
                     raw: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows: list[dict] = []

    def add(source: str, record_id: str, a_type: str, severity: str, detail: str) -> None:
        rows.append({"source": source, "record_id": record_id, "type": a_type,
                     "severity": severity, "detail": detail})

    orders, payments = clean["orders"], clean["payments"]
    raw_orders = raw["orders"]

    # Rule: order total far above the typical order (z-score only — the
    # price distribution is skewed, so IQR alone flags legitimate big orders).
    if len(orders):
        mask = _zscore_outliers(orders["line_total"])
        for _, r in orders[mask].iterrows():
            add("orders", str(r["order_id"]), "amount_outlier", "high",
                f"line_total ₹{r['line_total']:,.0f} is far above the typical order "
                f"(median ₹{orders['line_total'].median():,.0f})")

    # Rule: orphan orders — customer_id with no matching customer in the
    # raw feed (clean-set orphans are just knock-on effects of rejected rows).
    known_customers = set(raw["customers"]["customer_id"])
    for _, r in orders[~orders["customer_id"].isin(known_customers)].iterrows():
        add("orders", str(r["order_id"]), "orphan_customer", "medium",
            f"customer_id {r['customer_id']} has no matching customer record")

    # Rule: orphan payments — order_id with no matching order.
    known_orders = set(raw_orders["order_id"])
    for _, r in payments[~payments["order_id"].isin(known_orders)].iterrows():
        add("payments", str(r["payment_id"]), "orphan_order", "medium",
            f"order_id {r['order_id']} has no matching order record")

    # Rule: duplicate keys in the raw feed (caught before dedupe).
    for source, pk in (("customers", "customer_id"), ("orders", "order_id"),
                       ("payments", "payment_id")):
        dupes = raw[source][raw[source].duplicated(subset=[pk], keep=False)]
        for pk_val in dupes[pk].unique()[:20]:  # cap the noise
            add(source, str(pk_val), "duplicate_key", "low",
                f"{pk} {pk_val} appeared {int((dupes[pk] == pk_val).sum())} times in the raw feed")

    # Rule: individual payments that don't match their order total (within 50%).
    # Checked per payment, one flag per order, so an order paid twice is not
    # counted once per payment.
    order_totals = orders.groupby("order_id")["line_total"].sum()
    flagged_orders: set[str] = set()
    for _, r in payments.iterrows():
        oid = str(r["order_id"])
        if oid in order_totals and oid not in flagged_orders:
            expected = order_totals[oid]
            if abs(float(r["amount"]) - expected) / max(expected, 1) > 0.5:
                flagged_orders.add(oid)
                add("payments", oid, "payment_mismatch", "high",
                    f"paid ₹{float(r['amount']):,.0f} vs order total ₹{expected:,.0f} "
                    f"({(float(r['amount']) - expected) / expected:+.0%} difference)")

    df = pd.DataFrame(rows, columns=["source", "record_id", "type", "severity", "detail"])
    print(f"anomalies: {len(df)} found "
          f"({(df['severity'] == 'high').sum() if len(df) else 0} high, "
          f"{(df['severity'] == 'medium').sum() if len(df) else 0} medium, "
          f"{(df['severity'] == 'low').sum() if len(df) else 0} low)")
    return df
