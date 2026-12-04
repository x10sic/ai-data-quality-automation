"""Shared settings for AutoDQ. Everything comes from env vars with safe defaults.

No secrets are hard-coded here. Copy .env.example to .env and fill it in.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
REPORTS_DIR = BASE_DIR / "reports"

# --- Database: Postgres when DATABASE_URL is set, else SQLite fallback ---
DATABASE_URL = os.getenv("DATABASE_URL", "")
SQLITE_PATH = PROCESSED_DIR / "autodq.db"

# --- GenAI: Gemini (free tier) first when a key is present, then Ollama,
# --- then the built-in rule-based fallback (no key needed at all). ---
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "auto")  # auto | gemini | ollama | rule-based

# --- Automation: only used when set; otherwise reports are written to disk. ---
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587") or 587)
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
REPORT_EMAIL_TO = os.getenv("REPORT_EMAIL_TO", "")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

RANDOM_SEED = 42
