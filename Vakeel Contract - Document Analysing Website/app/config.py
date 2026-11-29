import os
from pathlib import Path

from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
load_dotenv(ROOT_DIR / ".env")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://root:mypassword@localhost:27017")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")

ALLOWED_EXTENSIONS = [".pdf", ".txt"]
MAX_FILE_SIZE_MB = 10
MAX_ANALYSIS_CHARS = 30000  # contract text sent to the model (longer text is truncated)
UPLOAD_DIR = str(ROOT_DIR / "uploads")
FRONTEND_DIR = ROOT_DIR / "frontend"
