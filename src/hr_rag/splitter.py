from __future__ import annotations

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

SEPARATORS = ["\n## ", "\n### ", "\n#### ", "\n\n", "\n", ". ", " ", ""]


def _is_header_only(text: str) -> bool:
    return "Source Attribution:" in text and "\n## " not in text and not text.lstrip().startswith("## ")


def split_policy_documents(
    documents: list[Document],
    *,
    chunk_size: int = 950,
    chunk_overlap: int = 120,
) -> list[Document]:
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size.")

    useful_docs = [doc for doc in documents if not _is_header_only(doc.page_content)]
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=SEPARATORS,
        length_function=len,
        add_start_index=True,
    )
    chunks = splitter.split_documents(useful_docs)

    for i, chunk in enumerate(chunks, start=1):
        page = chunk.metadata.get("page", "?")
        section = chunk.metadata.get("section", "General")
        chunk.metadata["chunk_id"] = f"chunk_{i:03d}"
        chunk.metadata["citation"] = f"Page {page}, Section: {section}"

    return chunks
