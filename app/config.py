import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))
RAW_DIR = DATA_DIR / "raw"
PAGES_DIR = DATA_DIR / "pages"
for _d in (RAW_DIR, PAGES_DIR):
    _d.mkdir(parents=True, exist_ok=True)

OCR_ENGINE = os.getenv("OCR_ENGINE", "tesseract").lower()
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
CONF_THRESHOLD = float(os.getenv("CONF_THRESHOLD", "0.80"))
DATE_DAYFIRST = os.getenv("DATE_DAYFIRST", "true").lower() == "true"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR / 'invoicepilot.db'}")
MIN_HISTORY_FOR_IFOREST = 20
FIELDS = ["vendor", "invoice_number", "date", "subtotal", "tax", "total"]
