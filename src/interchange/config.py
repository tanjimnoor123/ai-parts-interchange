from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

_PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _path(env_key: str, default: str) -> Path:
    p = os.getenv(env_key, default)
    return Path(p) if Path(p).is_absolute() else _PROJECT_ROOT / p


NEO4J_URI = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USERNAME", os.getenv("NEO4J_USER", "neo4j"))
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")

CHROMA_PERSIST_DIR = _path("CHROMA_PERSIST_DIR", "data/chroma")
PARTS_JSONL = _path("PARTS_JSONL", "data/raw_parts/sample_parts.jsonl")
MANUALS_DIR = _path("MANUALS_DIR", "data/manuals")

# LLM model names
# Default updated to a generally available Gemini model for new users.
GEMINI_CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-2.5-flash")
GEMINI_EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "models/text-embedding-004")

BRANDS = ("Toyota", "Honda", "Acura", "Lexus")
SEED_CATEGORIES = ("Alternator", "Brake pad (front)", "Oxygen sensor (upstream)")
