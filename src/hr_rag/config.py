from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)


DEFAULT_GROQ_MODELS: tuple[str, ...] = (
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
)
DEFAULT_GEMINI_MODEL: str = "gemini-2.5-flash"

NOT_FOUND_MESSAGE: str = (
    "I could not find this information in the provided HR policy document. "
    "Please check with HR directly or ask a question covered by the policy."
)


@dataclass(frozen=True)
class Settings:

    project_root: Path = PROJECT_ROOT
    policy_path: Path = PROJECT_ROOT / "data" / "hr_leave_policy.md"
    chroma_dir: Path = PROJECT_ROOT / "chroma_db"
    chroma_collection: str = "hr_leave_policy"

    chunk_size: int = int(os.getenv("CHUNK_SIZE", "950"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "120"))

    embedding_provider: str = os.getenv("EMBEDDING_PROVIDER", "sentence_transformers").strip().lower()
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2").strip()
    jina_api_key: str = os.getenv("JINA_API_KEY", "").strip()
    jina_embedding_model: str = os.getenv("JINA_EMBEDDING_MODEL", "jina-embeddings-v3").strip()

    top_k: int = int(os.getenv("TOP_K", "3"))
    max_revision_rounds: int = int(os.getenv("MAX_REVISION_ROUNDS", "2"))

    llm_provider: str = os.getenv("LLM_PROVIDER", "groq").strip().lower()
    llm_model: str = os.getenv("LLM_MODEL", "").strip()
    answerer_model: str = os.getenv("ANSWERER_MODEL", "").strip()
    checker_model: str = os.getenv("CHECKER_MODEL", "").strip()
    llm_temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.0"))
    groq_api_key: str = os.getenv("GROQ_API_KEY", "").strip()
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()

    @property
    def has_llm_key(self) -> bool:
        if self.llm_provider == "groq" and self.groq_api_key:
            return True
        if self.llm_provider == "gemini" and self.gemini_api_key:
            return True
        return bool(self.groq_api_key or self.gemini_api_key)

    @property
    def resolved_provider(self) -> str:
        if self.llm_provider == "groq" and self.groq_api_key:
            return "groq"
        if self.llm_provider == "gemini" and self.gemini_api_key:
            return "gemini"
        if self.groq_api_key:
            return "groq"
        if self.gemini_api_key:
            return "gemini"
        return self.llm_provider

    def masked_summary(self) -> dict[str, str | int | float | bool]:
        return {
            "policy_file": str(self.policy_path.name),
            "chroma_collection": self.chroma_collection,
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "embedding_provider": self.embedding_provider,
            "embedding_model": (
                self.jina_embedding_model
                if self.embedding_provider == "jina"
                else self.embedding_model
            ),
            "top_k": self.top_k,
            "max_revision_rounds": self.max_revision_rounds,
            "llm_provider": self.resolved_provider,
            "llm_temperature": self.llm_temperature,
            "groq_key_set": bool(self.groq_api_key),
            "gemini_key_set": bool(self.gemini_api_key),
            "jina_key_set": bool(self.jina_api_key),
        }


def _env_or_secret(key: str, default: str = "") -> str:
    val = os.getenv(key)
    if val is not None and val != "":
        return val
    try:
        import streamlit as st

        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return default


def get_settings() -> Settings:
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    return Settings(
        chunk_size=int(_env_or_secret("CHUNK_SIZE", "950")),
        chunk_overlap=int(_env_or_secret("CHUNK_OVERLAP", "120")),
        embedding_provider=_env_or_secret("EMBEDDING_PROVIDER", "sentence_transformers").strip().lower(),
        embedding_model=_env_or_secret("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2").strip(),
        jina_api_key=_env_or_secret("JINA_API_KEY", "").strip(),
        jina_embedding_model=_env_or_secret("JINA_EMBEDDING_MODEL", "jina-embeddings-v3").strip(),
        top_k=int(_env_or_secret("TOP_K", "3")),
        max_revision_rounds=int(_env_or_secret("MAX_REVISION_ROUNDS", "2")),
        llm_provider=_env_or_secret("LLM_PROVIDER", "groq").strip().lower(),
        llm_model=_env_or_secret("LLM_MODEL", "").strip(),
        answerer_model=_env_or_secret("ANSWERER_MODEL", "").strip(),
        checker_model=_env_or_secret("CHECKER_MODEL", "").strip(),
        llm_temperature=float(_env_or_secret("LLM_TEMPERATURE", "0.0")),
        groq_api_key=_env_or_secret("GROQ_API_KEY", "").strip(),
        gemini_api_key=_env_or_secret("GEMINI_API_KEY", "").strip(),
    )
