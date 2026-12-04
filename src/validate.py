"""Data-quality validation: completeness, uniqueness, validity, consistency, timeliness.

Each dimension is scored 0-100 per source; the overall quality score is the
mean of the five. Every check also returns the offending row count so the
report can say *what* is wrong, not just *how much*.
"""
import re
from dataclasses import dataclass, field

import pandas as pd

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# Required (non-blank) columns per source.
REQUIRED = {
    "customers": ["customer_id", "name", "email", "signup_date", "region"],
    "orders": ["order_id", "customer_id", "order_date", "product", "quantity", "unit_price"],
    "payments": ["payment_id", "order_id", "payment_date", "amount", "method"],
}

DATE_COLS = {"customers": "signup_date", "orders": "order_date", "payments": "payment_date"}


@dataclass
class QualityReport:
    source: str
    rows: int
    scores: dict[str, float] = field(default_factory=dict)
    issues: dict[str, int] = field(default_factory=dict)

    @property
    def overall(self) -> float:
        return round(sum(self.scores.values()) / len(self.scores), 1) if self.scores else 0.0


def _pct(numerator: int, denominator: int) -> float:
    return round(100.0 * numerator / denominator, 1) if denominator else 100.0


def _parse_dates(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, errors="coerce", format="mixed", dayfirst=True)


def validate(df: pd.DataFrame, source: str, ref_ids: dict[str, set] | None = None) -> QualityReport:
    """Validate one frame. ref_ids maps e.g. {'customers': {...ids}} for FK checks."""
    ref_ids = ref_ids or {}
    report = QualityReport(source=source, rows=len(df))
    n = len(df)
    if n == 0:
        report.scores = {d: 0.0 for d in
                         ("completeness", "uniqueness", "validity", "consistency", "timeliness")}
        return report

    # 1. Completeness — required fields present and non-blank.
    missing = 0
    for col in REQUIRED[source]:
        missing += int((df[col].astype(str).str.strip() == "").sum()) if col in df else n
    cells = n * len(REQUIRED[source])
    report.scores["completeness"] = _pct(cells - missing, cells)
    report.issues["missing_required_values"] = missing

    # 2. Uniqueness — primary key duplicated.
    pk = {"customers": "customer_id", "orders": "order_id", "payments": "payment_id"}[source]
    dupes = int(df.duplicated(subset=[pk]).sum())
    report.scores["uniqueness"] = _pct(n - dupes, n)
    report.issues["duplicate_keys"] = dupes

    # 3. Validity — formats and ranges.
    invalid = 0
    if source == "customers":
        invalid += int((~df["email"].astype(str).str.match(EMAIL_RE)).sum())
    if source == "orders":
        qty = pd.to_numeric(df["quantity"], errors="coerce")
        price = pd.to_numeric(df["unit_price"], errors="coerce")
        invalid += int(((qty <= 0) | (qty > 50) | qty.isna()).sum())
        invalid += int(((price <= 0) | (price > 200000) | price.isna()).sum())
    if source == "payments":
        amt = pd.to_numeric(df["amount"], errors="coerce")
        invalid += int(((amt <= 0) | (amt > 1000000) | amt.isna()).sum())
    report.scores["validity"] = _pct(n - min(invalid, n), n)
    report.issues["invalid_values"] = invalid

    # 4. Consistency — foreign keys resolve to a known record.
    orphan = 0
    if source == "orders" and "customers" in ref_ids:
        orphan = int((~df["customer_id"].isin(ref_ids["customers"])).sum())
    if source == "payments" and "orders" in ref_ids:
        orphan = int((~df["order_id"].isin(ref_ids["orders"])).sum())
    report.scores["consistency"] = _pct(n - orphan, n)
    report.issues["orphan_references"] = orphan

    # 5. Timeliness — dates parse and are not in the future.
    dates = _parse_dates(df[DATE_COLS[source]])
    bad = int(dates.isna().sum())
    future = int((dates > pd.Timestamp.today()).sum())
    report.scores["timeliness"] = _pct(n - bad - future, n)
    report.issues["unparseable_dates"] = bad
    report.issues["future_dates"] = future

    return report


def validate_all(frames: dict[str, pd.DataFrame]) -> dict[str, QualityReport]:
    ref_ids = {
        "customers": set(frames["customers"]["customer_id"]),
        "orders": set(frames["orders"]["order_id"]),
    }
    reports = {}
    for name, df in frames.items():
        reports[name] = validate(df, name, ref_ids)
        r = reports[name]
        print(f"validate: {name}: overall {r.overall}/100  {r.scores}  issues={r.issues}")
    return reports
