from __future__ import annotations

import requests
from langchain_core.embeddings import Embeddings

from hr_rag.config import Settings, get_settings


class JinaRESTEmbeddings(Embeddings):

    API_URL = "https://api.jina.ai/v1/embeddings"

    def __init__(self, api_key: str, model: str = "jina-embeddings-v3") -> None:
        if not api_key:
            raise ValueError(
                "JINA_API_KEY is required when EMBEDDING_PROVIDER=jina. "
                "Switch back to EMBEDDING_PROVIDER=sentence_transformers for zero-key local embeddings."
            )
        self.api_key = api_key
        self.model = model

    def _embed(self, texts: list[str], task: str) -> list[list[float]]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "task": task,
            "input": texts,
        }
        response = requests.post(self.API_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()["data"]
        data_sorted = sorted(data, key=lambda item: item["index"])
        return [item["embedding"] for item in data_sorted]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._embed(texts, task="retrieval.passage")

    def embed_query(self, text: str) -> list[float]:
        return self._embed([text], task="retrieval.query")[0]


class SentenceTransformerEmbeddings(Embeddings):

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self._model = SentenceTransformer(model_name)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = self._model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return vectors.tolist()

    def embed_query(self, text: str) -> list[float]:
        vector = self._model.encode(text, normalize_embeddings=True, show_progress_bar=False)
        return vector.tolist()


def get_embeddings(settings: Settings | None = None) -> Embeddings:
    cfg = settings or get_settings()
    if cfg.embedding_provider == "jina":
        return JinaRESTEmbeddings(api_key=cfg.jina_api_key, model=cfg.jina_embedding_model)
    return SentenceTransformerEmbeddings(model_name=cfg.embedding_model)
