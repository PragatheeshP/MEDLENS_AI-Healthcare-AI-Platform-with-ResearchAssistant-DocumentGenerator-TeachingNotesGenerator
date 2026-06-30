"""
shared/config.py
Single .env loader. All modules import from here.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the project root (medlens_unified/)
_root = Path(__file__).resolve().parent.parent
load_dotenv(_root / ".env")

# ── API Keys ──────────────────────────────────────────────
GROQ_API_KEY    = os.environ.get("GROQ_API_KEY", "")
SARVAM_API_KEY  = os.environ.get("SARVAM_API_KEY", "")
PUBMED_EMAIL    = os.environ.get("PUBMED_EMAIL", "")

# ── LLM Models ────────────────────────────────────────────
GROQ_TEXT_MODEL   = "llama-3.3-70b-versatile"
GROQ_VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"
SARVAM_MODEL      = "sarvam-30b"

# ── Clinical module constants ──────────────────────────────
SPECIALTIES = [
    "Dentistry", "ENT", "Ophthalmology",
    "Dermatology", "Plastic Surgery", "General Surgery",
]
DOCUMENT_TYPES = [
    "Operative Notes", "Clinical Notes", "Consultation Notes",
    "Progress Notes", "Discharge Summaries",
]
EXPORT_FORMATS = ["pdf", "word", "excel"]

# ── Research module paths ──────────────────────────────────
DB_PATH     = str(_root / "medlens_poc.db")
CHROMA_PATH = str(_root / "chroma_store")

EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
