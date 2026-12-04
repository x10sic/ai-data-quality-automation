"""GenAI report: turn DQ scores + anomalies into a plain-English summary.

Provider order (LLM_PROVIDER=auto, the default):
  1. Gemini (free tier) when GOOGLE_API_KEY is set
  2. Ollama locally when it answers on OLLAMA_BASE_URL
  3. Rule-based fallback — always works, no key, no network

The fallback is a real report, not an error message: it names the worst
source, the top anomaly types, the revenue at risk, and 3 next actions.
"""
from __future__ import annotations

import pandas as pd

from config import (GEMINI_MODEL, GOOGLE_API_KEY, LLM_PROVIDER,
                    OLLAMA_BASE_URL, OLLAMA_MODEL)


def _stats_block(scores: pd.DataFrame, anomalies: pd.DataFrame,
                 clean: dict[str, pd.DataFrame], raw: dict[str, pd.DataFrame]) -> str:
    lines = []
    for _, r in scores.iterrows():
        lines.append(f"- {r['source']}: quality {r['overall']}/100 "
                     f"({r['rows_in']} in, {r['rows_clean']} clean)")
    if len(anomalies):
        top = anomalies["type"].value_counts().head(3)
        lines.append("Top anomaly types: " + ", ".join(
            f"{t} ({c})" for t, c in top.items()))
    revenue_lost = 0.0
    if "orders" in raw and "orders" in clean:
        # Only plausible rows count toward "revenue at risk" — the injected
        # 999,999-price / qty-99 rows would otherwise dominate the figure.
        raw_orders = raw["orders"]
        qty = pd.to_numeric(raw_orders["quantity"], errors="coerce")
        price = pd.to_numeric(raw_orders["unit_price"], errors="coerce")
        plausible = (qty.between(1, 50)) & (price > 0) & (price < 200000)
        raw_total = (qty[plausible] * price[plausible]).sum()
        clean_total = clean["orders"]["line_total"].sum() if len(clean["orders"]) else 0
        revenue_lost = max(raw_total - clean_total, 0)
    lines.append(f"Revenue in rejected order rows: ~₹{revenue_lost:,.0f} "
                 f"(needs review before it is written off)")
    return "\n".join(lines)


def _rule_based_report(scores: pd.DataFrame, anomalies: pd.DataFrame,
                       clean: dict[str, pd.DataFrame],
                       raw: dict[str, pd.DataFrame]) -> tuple[str, str]:
    worst = scores.loc[scores["overall"].idxmin()]
    best = scores.loc[scores["overall"].idxmax()]
    high = int((anomalies["severity"] == "high").sum()) if len(anomalies) else 0
    body = f"""## What happened

{best['source'].title()} is the cleanest source at {best['overall']}/100, while
{worst['source'].title()} is the weakest at {worst['overall']}/100. Across all
sources, {len(anomalies)} anomalies were flagged, {high} of them high severity.

{_stats_block(scores, anomalies, clean, raw)}

## What it means

- The weak spots are mostly bad dates, duplicates and orphan references —
  classic ERP-extract problems, not a broken source system.
- High-severity anomalies are concentrated in amounts and payment mismatches,
  so finance should review those before the numbers go into a report.
- Rejected rows are kept with a reason (see *_rejected.csv), so nothing is
  lost — it can be fixed upstream and re-run.

## Next actions

1. Ask the source owner to fix the {worst['source']} extract (dates + duplicates).
2. Review the {high} high-severity anomalies first — they carry the revenue risk.
3. Re-run the pipeline after the fix; the quality score should move, not just
   the row count.
"""
    return body, "rule-based (no API key)"


def _try_gemini(prompt: str) -> str | None:
    if not GOOGLE_API_KEY:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=GOOGLE_API_KEY)
        resp = genai.GenerativeModel(GEMINI_MODEL).generate_content(prompt)
        return resp.text.strip()
    except Exception as exc:  # noqa: BLE001 — fall through to the next provider
        print(f"genai: Gemini failed ({exc}); trying next provider")
        return None


def _try_ollama(prompt: str) -> str | None:
    try:
        import requests
        resp = requests.post(f"{OLLAMA_BASE_URL.rstrip('/')}/api/generate",
                             json={"model": OLLAMA_MODEL, "prompt": prompt,
                                   "stream": False}, timeout=60)
        if resp.status_code == 200:
            return resp.json().get("response", "").strip() or None
    except Exception as exc:  # noqa: BLE001
        print(f"genai: Ollama failed ({exc}); using rule-based fallback")
    return None


def generate_report(scores: pd.DataFrame, anomalies: pd.DataFrame,
                    clean: dict[str, pd.DataFrame],
                    raw: dict[str, pd.DataFrame]) -> tuple[str, str]:
    """Return (markdown_body, provider_label)."""
    stats = _stats_block(scores, anomalies, clean, raw)
    prompt = ("You are a data analyst writing a short stakeholder update. "
              "Use plain English, no jargon. Keep it under 250 words, with "
              "'What happened', 'What it means' and 'Next actions' sections.\n\n"
              f"Data quality + anomaly summary:\n{stats}")
    provider = LLM_PROVIDER
    if provider in ("auto", "gemini"):
        text = _try_gemini(prompt)
        if text:
            return text, f"Gemini ({GEMINI_MODEL})"
    if provider in ("auto", "ollama"):
        text = _try_ollama(prompt)
        if text:
            return text, f"Ollama ({OLLAMA_MODEL})"
    if provider == "gemini" and not GOOGLE_API_KEY:
        print("genai: LLM_PROVIDER=gemini but GOOGLE_API_KEY is empty; using fallback")
    body, label = _rule_based_report(scores, anomalies, clean, raw)
    return body, label
