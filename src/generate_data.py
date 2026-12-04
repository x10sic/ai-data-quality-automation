"""Generate seeded synthetic raw data — SAP-ERP-like, 100% fake.

Three sources, deliberately messy, the way real ERP extracts arrive:
duplicates, bad dates, missing values, negative amounts, mismatched IDs.
No real people, no client data. Seed is fixed, so every run is reproducible.

Usage:  python src/generate_data.py
"""
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from config import RANDOM_SEED, RAW_DIR

FIRST = ["Aarav", "Meera", "Rohan", "Priya", "Kabir", "Ananya", "Vikram",
         "Sana", "Arjun", "Nisha", "Dev", "Isha", "Rahul", "Kavya", "Manav"]
LAST = ["Sharma", "Patel", "Iyer", "Khan", "Reddy", "Nair", "Gupta", "Das",
        "Singh", "Joshi", "Menon", "Agarwal", "Chopra", "Rao", "Bhat"]
REGIONS = ["North", "South", "East", "West", "Central"]
SEGMENTS = ["Retail", "Wholesale", "Online", "Enterprise"]
PRODUCTS = [("Laptop Pro 14", "Electronics", 64999), ("Office Chair", "Furniture", 8999),
            ("Monitor 27in", "Electronics", 18499), ("Desk Lamp", "Furniture", 1499),
            ("Keyboard Mech", "Electronics", 4999), ("Notebook Pack", "Stationery", 499),
            ("Printer A4", "Electronics", 12999), ("Water Bottle", "Stationery", 799),
            ("Headphones", "Electronics", 3499), ("Filing Cabinet", "Furniture", 11999)]
METHODS = ["UPI", "Card", "NetBanking", "Cash", "Wallet"]
STATUSES = ["Completed", "Pending", "Failed", "Refunded"]


def _messy_date(rng: random.Random, start: date, end: date):
    """Mostly a valid date; sometimes blank, malformed, or in the future."""
    roll = rng.random()
    if roll < 0.03:
        return ""
    if roll < 0.05:
        return "31-02-2025"  # impossible date
    if roll < 0.07:
        return (date.today() + timedelta(days=rng.randint(1, 60))).isoformat()
    delta = (end - start).days
    d = start + timedelta(days=rng.randint(0, delta))
    # Mix formats, as ERP exports do.
    return d.strftime("%Y-%m-%d") if rng.random() < 0.8 else d.strftime("%d/%m/%Y")


def generate(seed: int = RANDOM_SEED) -> dict[str, pd.DataFrame]:
    rng = random.Random(seed)
    start, end = date(2025, 1, 1), date(2025, 12, 15)

    # --- customers: 400 ---
    customers = []
    for i in range(1, 401):
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        email = f"{name.lower().replace(' ', '.')}@example.com" if rng.random() > 0.04 else ""
        if rng.random() < 0.02:
            email = "not-an-email"
        customers.append({
            "customer_id": f"C{1000 + i}",
            "name": name,
            "email": email,
            "signup_date": _messy_date(rng, date(2023, 1, 1), end),
            "region": rng.choice(REGIONS) if rng.random() > 0.03 else "",
            "segment": rng.choice(SEGMENTS),
        })
    # Duplicated customer rows (same ID, slightly different name casing).
    for row in rng.sample(customers, 12):
        dup = dict(row)
        dup["name"] = dup["name"].upper()
        customers.append(dup)

    # --- orders: 1,200 ---
    orders = []
    for i in range(1, 1201):
        product, category, price = rng.choice(PRODUCTS)
        qty = rng.randint(1, 5)
        if rng.random() < 0.03:
            qty = rng.choice([-2, 0, 99])  # invalid / implausible quantity
        unit_price = price if rng.random() > 0.04 else rng.choice([-100, 0, 999999])
        cust = f"C{rng.randint(1001, 1400)}"
        if rng.random() < 0.04:
            cust = f"C{rng.randint(9000, 9999)}"  # orphan: no such customer
        orders.append({
            "order_id": f"ORD-{5000 + i}",
            "customer_id": cust,
            "order_date": _messy_date(rng, start, end),
            "product": product,
            "category": category,
            "quantity": qty,
            "unit_price": unit_price,
            "status": rng.choice(STATUSES),
        })
    for row in rng.sample(orders, 25):
        orders.append(dict(row))  # exact duplicate orders

    # --- payments: 900 — most match their order total, ~5% deliberately off ---
    order_totals = {o["order_id"]: o["quantity"] * o["unit_price"]
                    for o in orders if isinstance(o["quantity"], int)
                    and isinstance(o["unit_price"], (int, float))}
    payments = []
    for i in range(1, 901):
        order_id = f"ORD-{rng.randint(5001, 6200)}"
        if rng.random() < 0.05:
            order_id = f"ORD-{rng.randint(90000, 99999)}"  # orphan payment
        if order_id in order_totals and rng.random() < 0.92:
            amount = round(float(order_totals[order_id]), 2)
        else:
            amount = round(rng.uniform(500, 70000), 2)
        if rng.random() < 0.03:
            amount = rng.choice([-500.0, 0.0, 9999999.0])
        payments.append({
            "payment_id": f"PAY-{8000 + i}",
            "order_id": order_id,
            "payment_date": _messy_date(rng, start, end),
            "amount": amount,
            "method": rng.choice(METHODS) if rng.random() > 0.02 else "",
            "status": rng.choice(STATUSES),
        })
    for row in rng.sample(payments, 10):
        payments.append(dict(row))

    return {"customers": pd.DataFrame(customers),
            "orders": pd.DataFrame(orders),
            "payments": pd.DataFrame(payments)}


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    frames = generate()
    for name, df in frames.items():
        path = RAW_DIR / f"{name}.csv"
        df.to_csv(path, index=False)
        print(f"{name}: {len(df):,} rows -> {path}")


if __name__ == "__main__":
    main()
