from __future__ import annotations

import re
from pathlib import Path

from langchain_community.document_loaders import TextLoader
from langchain_core.documents import Document

PAGE_MARKER_RE = re.compile(r"<!--\s*PAGE:\s*(\d+)\s*-->", re.IGNORECASE)
HEADING_RE = re.compile(r"^(#{1,3})\s+(.+?)\s*$", re.MULTILINE)


def load_policy_markdown(
    file_path: Path | str,
    *,
    policy_title: str = "Wednesday Solutions — Employee Leave & Time-Off Policy",
    source_url: str = (
        "https://github.com/Wednesday-Solutions/Wednesday-Playbook/"
        "tree/master/employee-handbook"
    ),
) -> list[Document]:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Policy document not found at {path}. "
            "Place your 3–5 page HR policy markdown file at data/hr_leave_policy.md."
        )

    raw_docs = TextLoader(str(path), encoding="utf-8").load()
    full_text = raw_docs[0].page_content

    parts = PAGE_MARKER_RE.split(full_text)
    documents: list[Document] = []

    if len(parts) == 1:
        page_blocks = [("1", full_text)]
    else:
        page_blocks = []
        if parts[0].strip():
            page_blocks.append(("1", parts[0]))
        for idx in range(1, len(parts), 2):
            page_num = parts[idx].strip()
            page_body = parts[idx + 1] if idx + 1 < len(parts) else ""
            if page_body.strip():
                page_blocks.append((page_num, page_body))

    for page_num, page_body in page_blocks:
        section_splits = re.split(r"(?=^##\s+)", page_body.strip(), flags=re.MULTILINE)
        for block in section_splits:
            cleaned = block.strip()
            if not cleaned:
                continue
            heading_match = HEADING_RE.search(cleaned)
            section_name = (
                heading_match.group(2).replace("*", "").strip()
                if heading_match
                else f"General (Page {page_num})"
            )
            documents.append(
                Document(
                    page_content=cleaned,
                    metadata={
                        "source": path.name,
                        "source_url": source_url,
                        "policy_title": policy_title,
                        "page": int(page_num),
                        "section": section_name,
                    },
                )
            )

    return documents
