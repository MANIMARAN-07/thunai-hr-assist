from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from langchain_community.vectorstores import Chroma

from hr_rag.a2a_protocol import A2AArtifact, A2ATask, ANSWERER_CARD, CHECKER_CARD
from hr_rag.agents import AnswererAgent, CheckerAgent, CheckerReport
from hr_rag.config import NOT_FOUND_MESSAGE, Settings, get_settings
from hr_rag.embeddings import get_embeddings
from hr_rag.llm import get_llm
from hr_rag.tools import RetrievedChunk, retrieve_top_k_chunks
from hr_rag.vector_store import load_vector_store


@dataclass
class PipelineResult:

    question: str
    final_answer: str
    status: str
    rounds_used: int
    sources: list[str]
    chunks: list[RetrievedChunk]
    task: A2ATask
    last_report: CheckerReport | None = None
    answerer_model_label: str = ""
    checker_model_label: str = ""
    metadata: dict[str, object] = field(default_factory=dict)

    def format_full_output(self) -> str:
        lines: list[str] = [
            "=" * 72,
            f"QUESTION: {self.question}",
            "=" * 72,
            f"Retrieved {len(self.chunks)} chunks (ChromaDB) | "
            f"Answerer: {self.answerer_model_label} | Checker: {self.checker_model_label}",
            "",
            "--- AGENT-TO-AGENT (A2A) CONVERSATION ---",
        ]
        for msg in self.task.messages:
            lines.append(msg.format_terminal())

        lines.extend(
            [
                "=" * 72,
                f"FINAL VERIFIED ANSWER  [Status: {self.status} | Rounds: {self.rounds_used}]",
                "=" * 72,
                self.final_answer,
                "",
                "SOURCES:",
            ]
        )
        if self.sources:
            for src in self.sources:
                lines.append(f"  • {src}")
        else:
            lines.append("  • (No matching policy source confirmed)")
        lines.append("=" * 72)
        return "\n".join(lines)


def _format_checker_message(report: CheckerReport) -> str:
    lines = [f"Verdict: {report.status}"]
    if report.claim_checks:
        lines.append("Claim-by-claim check:")
        for item in report.claim_checks:
            mark = "SUPPORTED" if item.supported else "UNSUPPORTED"
            evidence = f" — {item.evidence}" if item.evidence else ""
            lines.append(f"  [{mark}] {item.statement}{evidence}")
    if report.unsupported_claims:
        lines.append("Unsupported statements flagged:")
        for claim in report.unsupported_claims:
            lines.append(f"  • {claim}")
    if report.feedback:
        lines.append(f"Feedback: {report.feedback}")
    return "\n".join(lines)


def _unique_sources(chunks: list[RetrievedChunk]) -> list[str]:
    seen: list[str] = []
    for c in chunks:
        if c.citation not in seen:
            seen.append(c.citation)
    return seen


def _looks_like_not_found(answer: str) -> bool:
    normalized = answer.lower()
    return (
        NOT_FOUND_MESSAGE.lower() in normalized
        or "could not find this information" in normalized
        or "does not contain" in normalized
        or "not mentioned in the provided" in normalized
    )


class PolicyRAGPipeline:

    def __init__(
        self,
        *,
        settings: Settings | None = None,
        store: Chroma | None = None,
        answerer: AnswererAgent | None = None,
        checker: CheckerAgent | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._store = store
        self._answerer = answerer
        self._checker = checker
        self.answerer_model_label = ""
        self.checker_model_label = ""

    def _ensure_store(self) -> Chroma:
        if self._store is None:
            embeddings = get_embeddings(self.settings)
            self._store = load_vector_store(
                embeddings,
                persist_dir=self.settings.chroma_dir,
                collection_name=self.settings.chroma_collection,
            )
        return self._store

    def _ensure_agents(self) -> tuple[AnswererAgent, CheckerAgent]:
        if self._answerer is None:
            llm_a, label_a = get_llm(role="answerer", settings=self.settings)
            self._answerer = AnswererAgent(llm_a)
            self.answerer_model_label = label_a
        elif not self.answerer_model_label:
            self.answerer_model_label = "Custom / Injected"

        if self._checker is None:
            llm_c, label_c = get_llm(role="checker", settings=self.settings)
            self._checker = CheckerAgent(llm_c)
            self.checker_model_label = label_c
        elif not self.checker_model_label:
            self.checker_model_label = "Custom / Injected"

        return self._answerer, self._checker

    def ask(
        self,
        question: str,
        *,
        conversation_context: str = "",
        on_progress: Callable[[str], None] | None = None,
    ) -> PipelineResult:
        def report_step(text: str) -> None:
            if on_progress is not None:
                on_progress(text)

        clean_question = question.strip()
        if not clean_question:
            raise ValueError("Question cannot be empty.")

        report_step("Opening policy library...")
        store = self._ensure_store()
        answerer, checker = self._ensure_agents()

        report_step("Searching the HR policy for matching sections...")
        chunks = retrieve_top_k_chunks(store, clean_question, k=self.settings.top_k)
        task = A2ATask(question=clean_question, status="working")
        task.artifacts.append(
            A2AArtifact(
                name="retrieved_chunks",
                data={"k": len(chunks), "chunks": [c.to_dict() for c in chunks]},
            )
        )

        max_attempts = 1 + self.settings.max_revision_rounds
        current_answer = ""
        feedback: str | None = None
        last_report: CheckerReport | None = None
        final_status = "MAX_ROUNDS_REACHED"
        rounds_used = 0

        for attempt in range(1, max_attempts + 1):
            rounds_used = attempt

            if attempt == 1:
                report_step("Agent 1 (Answerer) is drafting the answer...")
            else:
                report_step("Agent 1 (Answerer) is updating the draft from checker feedback...")

            current_answer = answerer.draft(
                clean_question,
                chunks,
                previous_answer=current_answer if attempt > 1 else None,
                checker_feedback=feedback if attempt > 1 else None,
                conversation_context=conversation_context,
            )
            task.add_message(
                sender=ANSWERER_CARD.name,
                recipient=CHECKER_CARD.name,
                role="answerer",
                round_number=attempt,
                content=current_answer,
                artifacts=[
                    A2AArtifact(
                        name=f"answer_draft_round_{attempt}",
                        mime_type="text/plain",
                        data={"text": current_answer, "attempt": attempt},
                    )
                ],
            )

            report_step("Agent 2 (Checker) is checking every claim against the policy...")
            last_report = checker.verify(clean_question, current_answer, chunks)
            task.add_message(
                sender=CHECKER_CARD.name,
                recipient=ANSWERER_CARD.name,
                role="checker",
                round_number=attempt,
                content=_format_checker_message(last_report),
                artifacts=[
                    A2AArtifact(
                        name=f"checker_audit_round_{attempt}",
                        data=last_report.model_dump(),
                    )
                ],
            )

            if last_report.is_approved:
                if _looks_like_not_found(current_answer):
                    final_status = "NOT_FOUND"
                    task.status = "not_found"
                else:
                    final_status = "APPROVED"
                    task.status = "completed"
                break

            feedback = last_report.feedback or "Remove all unsupported statements and cite exact chunks."
        else:
            task.status = "max_rounds_reached"
            if _looks_like_not_found(current_answer):
                final_status = "NOT_FOUND"

        report_step("Preparing final response...")
        task.rounds_used = rounds_used
        sources = [] if final_status == "NOT_FOUND" else _unique_sources(chunks)

        return PipelineResult(
            question=clean_question,
            final_answer=current_answer,
            status=final_status,
            rounds_used=rounds_used,
            sources=sources,
            chunks=chunks,
            task=task,
            last_report=last_report,
            answerer_model_label=self.answerer_model_label,
            checker_model_label=self.checker_model_label,
        )
