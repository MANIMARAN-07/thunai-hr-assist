from __future__ import annotations

import shutil
from pathlib import Path

from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from hr_rag.config import Settings, get_settings
from hr_rag.document_loader import load_policy_markdown
from hr_rag.embeddings import get_embeddings
from hr_rag.splitter import split_policy_documents


def build_vector_store(
    chunks: list[Document],
    embeddings: Embeddings,
    *,
    persist_dir: Path,
    collection_name: str,
    reset: bool = True,
) -> Chroma:
    if reset and persist_dir.exists():
        shutil.rmtree(persist_dir)
    persist_dir.mkdir(parents=True, exist_ok=True)

    ids = [str(chunk.metadata.get("chunk_id", f"chunk_{i:03d}")) for i, chunk in enumerate(chunks, 1)]
    return Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        ids=ids,
        collection_name=collection_name,
        persist_directory=str(persist_dir),
    )


def load_vector_store(
    embeddings: Embeddings,
    *,
    persist_dir: Path,
    collection_name: str,
) -> Chroma:
    if not persist_dir.exists():
        raise FileNotFoundError(
            f"ChromaDB directory not found at {persist_dir}. "
            "Run ingestion first: `uv run python main.py --ingest`."
        )
    return Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        persist_directory=str(persist_dir),
    )


def ingest_policy(
    settings: Settings | None = None,
    *,
    reset: bool = True,
) -> tuple[int, int, Chroma]:
    cfg = settings or get_settings()
    docs = load_policy_markdown(cfg.policy_path)
    chunks = split_policy_documents(
        docs,
        chunk_size=cfg.chunk_size,
        chunk_overlap=cfg.chunk_overlap,
    )
    embeddings = get_embeddings(cfg)
    store = build_vector_store(
        chunks,
        embeddings,
        persist_dir=cfg.chroma_dir,
        collection_name=cfg.chroma_collection,
        reset=reset,
    )
    return len(docs), len(chunks), store


def similarity_search_top_k(
    store: Chroma,
    query: str,
    *,
    k: int = 3,
) -> list[tuple[Document, float]]:
    return store.similarity_search_with_score(query, k=k)
