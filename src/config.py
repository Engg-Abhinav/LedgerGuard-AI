"""Configuration, dual secret loading, and OS-safe storage paths."""

from __future__ import annotations

import os
import platform
from pathlib import Path
from dotenv import load_dotenv

PRIMARY_MODEL = "gemini-3.8-flash"
FALLBACK_MODEL = "openai/gpt-oss-120b"
EMBEDDING_MODEL = "gemini-embedding-2-preview"

SECRET_KEYS = (
    "GOOGLE_API_KEY",
    "GROQ_API_KEY",
    "LANGSMITH_TRACING",
    "LANGSMITH_API_KEY",
    "LANGSMITH_ENDPOINT",
    "LANGSMITH_PROJECT",
)

STORAGE_DIR = Path("/tmp/ledgerguard") if platform.system() == "Linux" else Path(".data")
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

MEMORY_DB_PATH = STORAGE_DIR / "memory.db"
CHECKPOINTS_DB_PATH = STORAGE_DIR / "checkpoints.db"
FAISS_INDEX_DIR = STORAGE_DIR / "faiss_index"

POLICIES_DIR = Path("data/policies")
SAMPLE_STATEMENTS_DIR = Path("data/sample_statements")


def load_secrets() -> None:
    """Load secrets from local .env, falling back to Streamlit secrets."""
    load_dotenv()
    try:
        import streamlit as st

        secrets = st.secrets
        for key in SECRET_KEYS:
            if not os.getenv(key) and key in secrets:
                os.environ[key] = str(secrets[key])
    except Exception:
        # Pure CLI or local runs without .streamlit/secrets.toml safely ignore this.
        pass
