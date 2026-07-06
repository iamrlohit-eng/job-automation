from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

SEARCH_KEYWORDS = os.getenv("SEARCH_KEYWORDS", "Java Developer")
LOCATION_FILTER = os.getenv("LOCATION_FILTER", "United States")
LOGIN_TIMEOUT_SECONDS = int(os.getenv("LOGIN_TIMEOUT_SECONDS", "180"))
SESSION_PATH = BASE_DIR / os.getenv("SESSION_PATH", "session/linkedin_state.json")
CREDENTIALS_PATH = BASE_DIR / os.getenv("CREDENTIALS_PATH", "credentials/credentials.json")
TOKEN_PATH = BASE_DIR / os.getenv("TOKEN_PATH", "credentials/token.json")
RESUME_PATH = BASE_DIR / os.getenv("RESUME_PATH", "resume.pdf")
RECIPIENTS_PATH = BASE_DIR / os.getenv("RECIPIENTS_PATH", "data/recipients.json")
JOBS_CSV_PATH = BASE_DIR / os.getenv("JOBS_CSV_PATH", "jobs.csv")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
