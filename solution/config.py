"""Settings from environment variables / .env (no secrets in code)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if (ROOT / ".env").exists():
    for line in (ROOT / ".env").read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

API_KEY = os.getenv("LLM_API_KEY", "")
BASE_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-20b")
PRICE_IN = float(os.getenv("PRICE_IN_PER_M", "0.17"))
PRICE_OUT = float(os.getenv("PRICE_OUT_PER_M", "0.36"))
TIMEOUT = float(os.getenv("LLM_TIMEOUT_S", "6"))
INDEX = ROOT / ".index" / "index.json"
MODULES = ["finance", "inventory", "sales", "procurement", "hr_payroll"]
