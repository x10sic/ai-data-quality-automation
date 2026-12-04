"""AutoDQ — AI Data Quality & Workflow Automation.

Streamlit dashboard: KPIs, quality by source, anomalies, GenAI summary.
Run:  streamlit run app.py   (after `python src/pipeline.py`)
"""
from pathlib import Path

import pandas as pd
import streamlit as st

BASE = Path(__file__).resolve().parent
PROCESSED = BASE / "data" / "processed"

st.set_page_config(page_title="AutoDQ — Data Quality Dashboard", layout="wide")
st.title("AutoDQ — AI Data Quality & Workflow Automation")
st.caption("Synthetic ERP-like data · rule-based + statistical anomaly detection · "
           "GenAI stakeholder summary")


@st.cache_data
def load_csv(name: str) -> pd.DataFrame:
    path = PROCESSED / name
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


scores = load_csv("dq_scores.csv")
anomalies = load_csv("anomalies.csv")
orders = load_csv("orders_clean.csv")
report_path = PROCESSED / "daily_report.md"

if scores.empty:
    st.warning("No processed data yet — run `python src/pipeline.py` first.")
    st.stop()

total_in = int(scores["rows_in"].sum())
total_clean = int(scores["rows_clean"].sum())
pct_clean = 100 * total_clean / total_in if total_in else 0
revenue = float(orders["line_total"].sum()) if "line_total" in orders else 0.0

c1, c2, c3, c4 = st.columns(4)
c1.metric("% rows clean", f"{pct_clean:.1f}%", f"{total_clean:,} / {total_in:,}")
c2.metric("Anomalies flagged", f"{len(anomalies)}",
          f"{int((anomalies['severity'] == 'high').sum()) if len(anomalies) else 0} high" if len(anomalies) else "")
c3.metric("Clean order revenue", f"₹{revenue:,.0f}")
c4.metric("Worst source", str(scores.loc[scores["overall"].idxmin(), "source"]),
          f"{scores['overall'].min():.1f}/100")

st.subheader("Data quality by source")
st.dataframe(scores[["source", "rows_in", "rows_clean", "overall",
                     "dq_completeness", "dq_uniqueness", "dq_validity",
                     "dq_consistency", "dq_timeliness"]], use_container_width=True)
st.bar_chart(scores.set_index("source")["overall"])

st.subheader("Anomalies")
if len(anomalies):
    st.dataframe(anomalies, use_container_width=True)
    st.bar_chart(anomalies["type"].value_counts())
else:
    st.success("No anomalies found.")

st.subheader("GenAI summary")
if report_path.exists():
    st.markdown(report_path.read_text(encoding="utf-8"))
else:
    st.info("No report yet — run the pipeline to generate one.")
