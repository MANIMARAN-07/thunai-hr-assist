from __future__ import annotations

import requests
from langchain_core.language_models.chat_models import BaseChatModel

from hr_rag.config import DEFAULT_GEMINI_MODEL, DEFAULT_GROQ_MODELS, Settings, get_settings


class MissingAPIKeyError(RuntimeError):
    pass


def list_groq_models(api_key: str) -> list[str]:
    try:
        resp = requests.get(
            "https://api.groq.com/openai/v1/models",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=10,
        )
        resp.raise_for_status()
        items = resp.json().get("data", [])
        return sorted(item["id"] for item in items if isinstance(item, dict) and "id" in item)
    except Exception:
        return []


def resolve_groq_model(api_key: str, requested_model: str = "") -> str:
    if requested_model:
        return requested_model

    available = list_groq_models(api_key)
    if not available:
        return DEFAULT_GROQ_MODELS[0]

    for candidate in DEFAULT_GROQ_MODELS:
        if candidate in available:
            return candidate

    excluded_tokens = ("whisper", "guard", "tts", "playai", "embed")
    chat_candidates = [m for m in available if not any(tok in m.lower() for tok in excluded_tokens)]
    return chat_candidates[0] if chat_candidates else available[0]


def get_llm(
    *,
    role: str = "answerer",
    settings: Settings | None = None,
    temperature: float | None = None,
) -> tuple[BaseChatModel, str]:
    cfg = settings or get_settings()
    if not cfg.has_llm_key:
        raise MissingAPIKeyError(
            "No free-tier cloud API key found in `.env`.\n"
            "Add ONE free key (no credit card required):\n"
            "  • Groq (recommended): https://console.groq.com/keys  -> set GROQ_API_KEY=...\n"
            "  • Gemini (free tier): https://aistudio.google.com/apikey -> set GEMINI_API_KEY=..."
        )

    temp = cfg.llm_temperature if temperature is None else temperature
    provider = cfg.resolved_provider
    role_override = cfg.answerer_model if role == "answerer" else cfg.checker_model
    requested_model = role_override or cfg.llm_model

    if provider == "groq":
        from langchain_groq import ChatGroq

        model_name = resolve_groq_model(cfg.groq_api_key, requested_model)
        llm = ChatGroq(
            api_key=cfg.groq_api_key,
            model=model_name,
            temperature=temp,
            max_retries=2,
            timeout=45,
        )
        return llm, f"Groq · {model_name}"

    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        model_name = requested_model or DEFAULT_GEMINI_MODEL
        llm = ChatGoogleGenerativeAI(
            google_api_key=cfg.gemini_api_key,
            model=model_name,
            temperature=temp,
            max_retries=2,
        )
        return llm, f"Gemini · {model_name}"

    raise ValueError(f"Unsupported LLM_PROVIDER={provider!r}. Use 'groq' or 'gemini'.")
