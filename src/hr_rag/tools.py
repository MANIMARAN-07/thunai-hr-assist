from __future__ import annotations

from dataclasses import dataclass

from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_core.tools import tool

from hr_rag.vector_store import similarity_search_top_k


@dataclass(frozen=True)
class RetrievedChunk:

    rank: int
    chunk_id: str
    page: int | str
    section: str
    citation: str
    score: float
    content: str

    def to_dict(self) -> dict[str, object]:
        return {
            "rank": self.rank,
            "chunk_id": self.chunk_id,
            "page": self.page,
            "section": self.section,
            "citation": self.citation,
            "score": round(float(self.score), 4),
            "content": self.content,
        }


def retrieve_top_k_chunks(
    store: Chroma,
    query: str,
    *,
    k: int = 3,
) -> list[RetrievedChunk]:
    results: list[tuple[Document, float]] = similarity_search_top_k(store, query, k=k)
    chunks: list[RetrievedChunk] = []
    for rank, (doc, score) in enumerate(results, start=1):
        page = doc.metadata.get("page", "?")
        section = doc.metadata.get("section", "General")
        citation = doc.metadata.get("citation", f"Page {page}, Section: {section}")
        chunks.append(
            RetrievedChunk(
                rank=rank,
                chunk_id=str(doc.metadata.get("chunk_id", f"chunk_{rank:03d}")),
                page=page,
                section=str(section),
                citation=str(citation),
                score=float(score),
                content=doc.page_content.strip(),
            )
        )
    return chunks


def format_chunks_for_prompt(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return "(No policy chunks were retrieved.)"
    blocks = []
    for c in chunks:
        blocks.append(
            f"[Chunk {c.rank} | {c.citation} | id={c.chunk_id} | L2 distance={c.score:.4f}]\n"
            f"{c.content}"
        )
    return "\n\n".join(blocks)


def make_policy_search_tool(store: Chroma, *, k: int = 3):

    @tool("retrieve_hr_policy")
    def retrieve_hr_policy(query: str) -> str:
        chunks = retrieve_top_k_chunks(store, query, k=k)
        return format_chunks_for_prompt(chunks)

    return retrieve_hr_policy
