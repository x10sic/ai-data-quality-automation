# AutoDQ — AI Data Quality & Workflow Automation

An end-to-end automated pipeline that ingests messy multi-source ERP-like
CSVs, scores their data quality, cleans them, detects anomalies, explains
them in plain English with GenAI, and automates the daily stakeholder
report — with a Streamlit dashboard and a Power BI guide.

> **All data is 100% synthetic** (seeded, reproducible). No real people,
> no client data, no employer names.

## Architecture

```mermaid
flowchart LR
    A["Raw CSVs<br/>customers · orders · payments<br/>(seeded, messy)"] --> B["ingest.py"]
    B --> C["validate.py<br/>completeness · uniqueness<br/>validity · consistency · timeliness"]
    C --> D["transform.py<br/>dedupe · fix dates ·<br/>reject with reason"]
    D --> E["detect_anomalies.py<br/>rules + z-score / IQR"]
    D --> F["load.py<br/>Postgres (Docker)<br/>or SQLite fallback"]
    C & E --> G["genai_report.py<br/>Gemini → Ollama →<br/>rule-based fallback"]
    G --> H["automate.py<br/>daily report · email /<br/>Telegram-ready"]
    D & E & G --> I["Streamlit dashboard<br/>app.py + Power BI guide"]
```

## What it does

| Step | File | Output |
|---|---|---|
| Ingest messy CSVs | `src/ingest.py` | row counts + columns per source |
| Score data quality (5 dimensions) | `src/validate.py` | `dq_scores.csv` — score per source |
| Clean, keep rejected rows with a reason | `src/transform.py` | `*_clean.csv`, `*_rejected.csv` |
| Detect anomalies (rules + z-score/IQR) | `src/detect_anomalies.py` | `anomalies.csv` |
| Load to Postgres / SQLite | `src/load.py` | `autodq` DB / `autodq.db` |
| Explain anomalies in plain English | `src/genai_report.py` | `daily_report.md` |
| Schedule + send the report | `src/automate.py`, `.github/workflows/daily-run.yml` | `reports/daily_report_YYYY-MM-DD.md` |
| Visualise | `app.py`, `powerbi/DASHBOARD_GUIDE.md` | Streamlit + Power BI dashboards |

## Tech stack

| Area | Tech |
|---|---|
| Language | Python 3.12, type hints where sensible |
| Data | pandas, NumPy |
| Database | Postgres 16 (Docker) with SQLite fallback — zero setup to demo |
| GenAI | Gemini free tier (`GOOGLE_API_KEY`) → Ollama → rule-based fallback (no key needed) |
| Dashboard | Streamlit, Power BI |
| Automation | GitHub Actions (daily 09:00 IST), SMTP / Telegram-ready |
| Infra | Docker, docker-compose |

## Quickstart

```bash
cp .env.example .env          # optional: add GOOGLE_API_KEY for Gemini
docker compose up -d db       # Postgres (skip this — SQLite fallback works)
pip install -r requirements.txt
python src/pipeline.py        # generate → validate → clean → detect → load → report
streamlit run app.py          # dashboard at http://localhost:8501
```

With no `.env` and no Postgres, the pipeline still runs end-to-end: the
SQLite fallback loads the data and the rule-based GenAI fallback writes a
readable report. Add a free Gemini key to get an LLM-written summary.

## Verified run (4 Dec 2026, local, SQLite fallback, no API key)

- Rows in: 2,547 (customers 412, orders 1,225, payments 910)
- Rows clean: 2,156 (84.6%) — customers 374, orders 1,034, payments 748; 391 rejected with reasons
- Quality scores: customers 97.6/100, orders 95.9/100, payments 95.4/100
- Anomalies: 186 (64 high, 80 medium, 42 low) — top types orphan_order 44, duplicate_key 42, orphan_customer 36
- Clean order revenue: ₹3,63,24,894; revenue in rejected order rows: ~₹31,87,387
- GenAI provider: rule-based fallback (no key); report at `data/processed/daily_report.md`
- Load: SQLite `data/processed/autodq.db` (5 tables); Postgres via `docker compose up -d db` was not tested here (Docker not installed on this machine)

## What each target role sees in this project

- **Data Analyst** — data-quality scoring, cleaning with audit trail
  (rejected rows kept with reasons), Power BI + Streamlit dashboards.
- **Data Engineer** — multi-source ingestion, Postgres/SQLite loading,
  Docker, GitHub Actions scheduling, reproducible seeded data.
- **Data Analyst with GenAI** — LLM layer that turns anomaly tables into
  a plain-English stakeholder report, with provider fallback.
- **AI & Workflow Automation** — the whole run is automated end-to-end:
  scheduled run, report packaging, email/Telegram-ready delivery.

## Project structure

```
ai-data-quality-automation/
├── app.py                     # Streamlit dashboard
├── src/
│   ├── config.py              # env-based settings
│   ├── generate_data.py       # seeded synthetic raw data
│   ├── ingest.py              # read raw CSVs
│   ├── validate.py            # 5-dimension DQ scoring
│   ├── transform.py           # cleaning + rejected rows
│   ├── detect_anomalies.py    # rules + z-score / IQR
│   ├── load.py                # Postgres / SQLite
│   ├── genai_report.py        # Gemini → Ollama → rule-based
│   ├── automate.py            # report packaging + email/Telegram
│   └── pipeline.py            # orchestrates everything
├── data/raw/                  # synthetic CSVs (committed, seeded)
├── data/processed/            # clean/rejected/scores/anomalies/report
├── powerbi/DASHBOARD_GUIDE.md
├── .github/workflows/daily-run.yml
├── docker-compose.yml  Dockerfile  requirements.txt
├── .env.example  .gitignore  LICENSE (MIT)
└── README.md
```

## Screenshots

<!-- TODO -->
- [ ] Streamlit dashboard (KPIs + anomaly table + GenAI summary)
- [ ] Power BI dashboard (see `powerbi/DASHBOARD_GUIDE.md`)

## TODO (for Abhishek)

- [ ] Add a free Gemini API key to `.env` and re-run for an LLM-written report
- [ ] Screenshot the Streamlit + Power BI dashboards and add them above
- [ ] Push to GitHub as a public repo under your account (`x10sic/ai-data-quality-automation`) and link it from the resume/LinkedIn
