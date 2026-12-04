# AutoDQ — AI Data Quality & Workflow Automation

An end-to-end automated pipeline that ingests messy multi-source ERP-like
CSVs, scores their data quality, cleans them, detects anomalies, explains
them in plain English with GenAI, and automates the daily stakeholder
report — with a Streamlit dashboard and a Power BI guide.

> **All data is 100% synthetic** (seeded, reproducible). No real people,
> no client data, no employer names.
>
> **Live dashboard:** https://ai-data-quality-automation-5bnwbewksfggo5prc3afgw.streamlit.app/
> **Repo:** https://github.com/x10sic/ai-data-quality-automation

## Architecture

```mermaid
flowchart LR
    A["Raw CSVs<br/>customers · orders · payments<br/>(seeded, messy)"] --> B["ingest.py"]
    B --> C["validate.py<br/>completeness · uniqueness<br/>validity · consistency · timeliness"]
    C --> D["transform.py<br/>dedupe · fix dates ·<br/>reject with reason"]
    D --> E["detect_anomalies.py<br/>rules + z-score / IQR"]
    D --> F["load.py<br/>Neon Postgres<br/>or SQLite fallback"]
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
| Load to Postgres / SQLite | `src/load.py` | Neon `neondb` DB / `autodq.db` |
| Explain anomalies in plain English | `src/genai_report.py` | `daily_report.md` |
| Schedule + send the report | `src/automate.py`, `.github/workflows/daily-run.yml` | `reports/daily_report_YYYY-MM-DD.md` |
| Visualise | `app.py`, `powerbi/DASHBOARD_GUIDE.md` | Streamlit + Power BI dashboards |

## Tech stack

| Area | Tech |
|---|---|
| Language | Python 3.12, type hints where sensible |
| Data | pandas, NumPy |
| Database | Neon Postgres 18 (free, Singapore) with SQLite fallback — zero setup to demo |
| GenAI | Gemini free tier (`GOOGLE_API_KEY`) → Ollama → rule-based fallback (no key needed) |
| Dashboard | Streamlit, Power BI |
| Automation | GitHub Actions (daily 09:00 IST), SMTP / Telegram-ready |
| Infra | Docker, docker-compose |

## Live deployment

- **Repo:** https://github.com/x10sic/ai-data-quality-automation — all 33 files live, including `.github/workflows/daily-run.yml` (added 4 Dec 2026)
- **Dashboard:** https://ai-data-quality-automation-5bnwbewksfggo5prc3afgw.streamlit.app/ (Streamlit Community Cloud, free) — deployed 4 Dec 2026
- **Database:** Neon Postgres 18, project `autodq` (Singapore, free plan, database `neondb`) — auto-suspends after 5 min idle, wakes on query, no manual restore
- **Daily run:** GitHub Actions, 09:00 IST daily, loads clean tables + scores + anomalies into Neon. Secrets: `DATABASE_URL` (set 4 Dec 2026), `GOOGLE_API_KEY` (set 4 Dec 2026). First manual run #1 succeeded 4 Dec 2026 in 7m 51s.
- **Local Neon test:** set `DATABASE_URL=<Neon connection string>` in `.env`, then `python src/pipeline.py` — it will print `load: ... -> postgres (DATABASE_URL)` instead of SQLite. See `NEON_SETUP.md` for the full steps.

## Quickstart

```bash
cp .env.example .env          # optional: DATABASE_URL (Neon) + GOOGLE_API_KEY (Gemini)
pip install -r requirements.txt
python src/pipeline.py        # generate → validate → clean → detect → load → report
streamlit run app.py          # dashboard at http://localhost:8501
```

With no `.env` and no Postgres, the pipeline still runs end-to-end: the
SQLite fallback loads the data and the rule-based GenAI fallback writes a
readable report. Add a Neon `DATABASE_URL` to load to Postgres, and a free
Gemini key to get an LLM-written summary. (Docker Postgres in
`docker-compose.yml` is still there as an alternative, but Neon is the
live database now.)

## Verified run (4 Dec 2026, local, SQLite fallback, no API key)

- Rows in: 2,547 (customers 412, orders 1,225, payments 910)
- Rows clean: 2,156 (84.6%) — customers 374, orders 1,034, payments 748; 391 rejected with reasons
- Quality scores: customers 97.6/100, orders 95.9/100, payments 95.4/100
- Anomalies: 186 (64 high, 80 medium, 42 low) — top types orphan_order 44, duplicate_key 42, orphan_customer 36
- Clean order revenue: ₹3,63,24,894; revenue in rejected order rows: ~₹31,87,387
- GenAI provider: rule-based fallback (no key); report at `data/processed/daily_report.md`
- Load: SQLite `data/processed/autodq.db` (5 tables); Postgres via `docker compose up -d db` was not tested here (Docker not installed on this machine)

### GitHub run #1 (4 Dec 2026, 7m 51s, succeeded)

Same pipeline, run on GitHub Actions with `DATABASE_URL` + `GOOGLE_API_KEY`
secrets — loads to Neon Postgres and writes an LLM report (artifact
`autodq-outputs.zip`). Note: the dashboard still shows the rule-based
report, because it reads the committed `data/processed/daily_report.md`,
which was generated locally without a key. The GitHub run's LLM report
lives only in the run artifact until the committed report is regenerated
with a key — see TODO below.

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
├── screenshots/               # live Streamlit dashboard screenshots
├── powerbi/DASHBOARD_GUIDE.md
├── .github/workflows/daily-run.yml
├── docker-compose.yml  Dockerfile  requirements.txt
├── .env.example  .gitignore  LICENSE (MIT)
└── README.md
```

## Screenshots

Live dashboard: https://ai-data-quality-automation-5bnwbewksfggo5prc3afgw.streamlit.app/

![Dashboard overview — 84.6% rows clean, 186 anomalies, ₹3,63,24,894 clean revenue](screenshots/dashboard-overview.png)

![Anomalies — amount outliers vs median order ₹14,997, orphan customers](screenshots/anomalies.png)

![GenAI summary — daily report (rule-based version shown; see note in Verified run)](screenshots/genai-summary.png)

- [ ] Power BI dashboard (see `powerbi/DASHBOARD_GUIDE.md`)

## TODO (for Abhishek)

- [x] Push to GitHub as a public repo under your account (`x10sic/ai-data-quality-automation`) — all 33 files live, 4 Dec 2026
- [x] Add `.github/workflows/daily-run.yml` (daily 09:00 IST run) — added by you via web UI, 4 Dec 2026
- [x] Set up Neon Postgres and add `DATABASE_URL` as a GitHub Secret — done 4 Dec 2026
- [x] Add a free Gemini API key as GitHub Secret `GOOGLE_API_KEY` — done 4 Dec 2026; run #1 succeeded with it
- [x] Deploy the Streamlit dashboard (Streamlit Community Cloud, free) and link it here — done 4 Dec 2026
- [x] Screenshot the Streamlit dashboard and add it above — done 4 Dec 2026
- [ ] Get the LLM-written report into the dashboard: run `python src/pipeline.py` locally with `GOOGLE_API_KEY` in `.env`, then commit the regenerated `data/processed/daily_report.md` — the dashboard reads that committed file, not the GitHub artifact
- [ ] Screenshot the Power BI dashboard and add it above
- [ ] Link this repo from the resume/LinkedIn under Personal Projects

## Free LLM options

AutoDQ's GenAI layer (`src/genai_report.py`) currently supports Gemini →
Ollama → rule-based fallback. For the daily GitHub run, only a hosted key
works — Ollama is local-only, so it can't run in GitHub Actions.

- **Gemini (recommended)** — free tier in Google AI Studio, generous limits,
  model `gemini-2.0-flash` already set in `src/config.py`. Add as GitHub
  Secret `GOOGLE_API_KEY`. No code change needed.
- **Groq (free tier)** — very fast, free models like Llama 3.3 70B, but
  needs a small code change in `genai_report.py` to add a Groq provider.
- **OpenRouter (free models)** — some models are free, but needs a code
  change and free-model availability changes often.
- **Hugging Face Inference (free)** — free tier, but needs a code change
  and is slower / rate-limited.
- **Ollama (local only)** — free, runs on your laptop with `llama3.1`,
  already supported. Good for local runs, not for the daily GitHub run.

Short answer: **stick with Gemini free** — it's the only one that works
with zero code changes, and it's what the workflow already expects.
