import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
CLAIMS_PATH = BASE_DIR / "claims.csv"
DOCUMENTS_DIR = BASE_DIR / "documents"
RESULTS_PATH = BASE_DIR / "results.csv"

load_dotenv(BASE_DIR / ".env")
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-lite-latest")

SECONDS_BETWEEN_REQUESTS = 4.5  # stays under 15 requests per minute
MAX_ATTEMPTS = 5