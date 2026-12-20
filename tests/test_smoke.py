from __future__ import annotations

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from langchain_core.documents import Document

from hr_rag.a2a_protocol import ANSWERER_CARD, CHECKER_CARD
from hr_rag.agents import CheckerReport, ClaimAudit, _parse_checker_json
from hr_rag.config import NOT_FOUND_MESSAGE, get_settings
from hr_rag.document_loader import load_policy_markdown
from hr_rag.pipeline import PolicyRAGPipeline
from hr_rag.splitter import split_policy_documents
from hr_rag.tools import RetrievedChunk


class _FakeStore:
    def similarity_search_with_score(self, query: str, k: int = 3):
        docs = [
            (
                Document(
                    page_content="Employees are entitled to 12 days of Annual Leave per year.",
                    metadata={"chunk_id": "chunk_001", "page": 2, "section": "Annual Leave (AL)", "citation": "Page 2, Section: Annual Leave (AL)"},
                ),
                0.21,
            ),
            (
                Document(
                    page_content="Unused Annual Leave may be carried forward up to a maximum limit of 45 days.",
                    metadata={"chunk_id": "chunk_002", "page": 2, "section": "Annual Leave (AL)", "citation": "Page 2, Section: Annual Leave (AL)"},
                ),
                0.28,
            ),
            (
                Document(
                    page_content="You can avail 8 days of SL/CL per year. Cannot be carried forward.",
                    metadata={"chunk_id": "chunk_003", "page": 1, "section": "Sick / Casual Leave (SL/CL)", "citation": "Page 1, Section: Sick / Casual Leave (SL/CL)"},
                ),
                0.45,
            ),
        ]
        return docs[:k]


class _FakeRevisionAnswerer:
    def __init__(self) -> None:
        self.calls = 0

    def draft(self, question, chunks, *, previous_answer=None, checker_feedback=None, conversation_context=""):
        self.calls += 1
        if self.calls == 1:
            return "You get 15 days of Annual Leave [Page 2, Section: Annual Leave (AL)]."
        assert checker_feedback is not None
        return "Employees get 12 days of Annual Leave per year [Page 2, Section: Annual Leave (AL)]."


class _FakeChecker:
    def __init__(self) -> None:
        self.calls = 0

    def verify(self, question, draft_answer, chunks) -> CheckerReport:
        self.calls += 1
        if "15 days" in draft_answer:
            return CheckerReport(
                status="REVISE",
                unsupported_claims=["15 days of Annual Leave is not in the policy."],
                feedback="Fix Annual Leave entitlement to 12 days per Page 2.",
                claim_checks=[ClaimAudit(statement="15 days Annual Leave", supported=False, evidence="Policy says 12")],
            )
        return CheckerReport(
            status="APPROVED",
            unsupported_claims=[],
            feedback="All claims verified against retrieved chunks.",
            claim_checks=[ClaimAudit(statement="12 days Annual Leave", supported=True, evidence="Page 2")],
        )


def test_loader_and_splitter_preserve_metadata():
    cfg = get_settings()
    docs = load_policy_markdown(cfg.policy_path)
    assert len(docs) >= 4
    pages = {d.metadata["page"] for d in docs}
    assert pages == {1, 2, 3, 4}

    chunks = split_policy_documents(docs, chunk_size=cfg.chunk_size, chunk_overlap=cfg.chunk_overlap)
    assert len(chunks) >= len(docs)
    assert all("page" in c.metadata and "section" in c.metadata and "citation" in c.metadata for c in chunks)


def test_a2a_cards_and_json_parser():
    assert ANSWERER_CARD.name == "Answerer Agent"
    assert CHECKER_CARD.name == "Checker Agent"

    raw = '{"status": "APPROVED", "unsupported_claims": [], "feedback": "check", "claim_checks": [{"statement": "x", "supported": false, "evidence": "missing"}]}'
    report = _parse_checker_json(raw)
    assert report.status == "REVISE"
    assert not report.is_approved


def test_two_agent_revision_loop():
    pipeline = PolicyRAGPipeline(
        store=_FakeStore(),
        answerer=_FakeRevisionAnswerer(),
        checker=_FakeChecker(),
    )
    result = pipeline.ask("How many Annual Leave days do I get?")
    assert result.status == "APPROVED"
    assert result.rounds_used == 2
    assert len(result.task.messages) == 4
    assert "12 days" in result.final_answer
    assert "Page 2, Section: Annual Leave (AL)" in result.sources


def test_unanswerable_returns_not_found_status():
    class _RefusingAnswerer:
        def draft(self, *args, **kwargs):
            return NOT_FOUND_MESSAGE

    class _ApprovingChecker:
        def verify(self, *args, **kwargs):
            return CheckerReport(status="APPROVED", feedback="Correctly refused.")

    pipeline = PolicyRAGPipeline(
        store=_FakeStore(),
        answerer=_RefusingAnswerer(),
        checker=_ApprovingChecker(),
    )
    result = pipeline.ask("Do you reimburse gym memberships?")
    assert result.status == "NOT_FOUND"
    assert result.sources == []
    assert "could not find" in result.final_answer.lower()
