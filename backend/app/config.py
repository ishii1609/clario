import os
from pathlib import Path

from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
SUPADATA_API_KEY = os.getenv("SUPADATA_API_KEY")
DATABASE_PATH = Path(os.getenv("VIDEO_DB_PATH", str(BACKEND_DIR / "videos.db")))
CHROMA_PATH = Path(os.getenv("CHROMA_PATH", str(BACKEND_DIR / "chroma_db")))
