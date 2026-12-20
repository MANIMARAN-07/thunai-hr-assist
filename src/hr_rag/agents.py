from __future__ import annotations

import json
import re
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from hr_rag.config import NOT_FOUND_MESSAGE
from hr_rag.tools import RetrievedChunk, format_chunks_for_prompt


class ClaimAudit(BaseModel):
    statement: str
    supported: bool
    evidence: str = ""


class CheckerReport(BaseModel):
    status: str = Field(description="APPROVED or REVISE")
    unsupported_claims: list[str] = Field(default_factory=list)
    feedback: str = ""
    claim_checks: list[ClaimAudit] = Field(default_factory=list)

    @property
    def is_approved(self) -> bool:
        return self.status.strip().upper() == "APPROVED"


ANSWERER_SYSTEM_PROMPT = f"""You are the Answerer helper for Thunai-HR Assist.

Rules:
- Read only the policy sections given to you.
- Write a clear, plain answer anyone can understand in 1 to 3 short sentences (or simple bullet points if there are a few items).
- Do not put page numbers, section tags, or source notes inside the answer itself. The app shows the source separately below.
- Do not guess, assume, or add outside facts, dates, or rules.
- If the policy sections do not contain the answer, reply with exactly:
"{NOT_FOUND_MESSAGE}"
"""

CHECKER_SYSTEM_PROMPT = """You are the Checker helper for Thunai-HR Assist.

Check every fact, number, and date in the Answerer's draft against the exact same 3 policy sections.

Rules:
- Approve (status="APPROVED") only if every claim is directly written in those 3 sections.
- If the Answerer honestly says the answer is not in the policy and the sections really lack it, approve it.
- If anything is wrong, guessed, or missing important facts from the sections, set status="REVISE" and explain simply what to fix.
- Write feedback in one short, plain sentence that any non-technical person can understand.
- Reply with JSON only:
{
  "status": "APPROVED" or "REVISE",
  "unsupported_claims": [],
  "feedback": "One short plain sentence.",
  "claim_checks": [
    {"statement": "short fact", "supported": true, "evidence": "Page X, Section: Y"}
  ]
}
"""


def _extract_text(response: Any) -> str:
    content = getattr(response, "content", response)
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
        return "\n".join(parts).strip()
    return str(content).strip()


def _parse_checker_json(raw_text: str) -> CheckerReport:
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start : end + 1]

    try:
        data = json.loads(cleaned)
        status = str(data.get("status", "REVISE")).strip().upper()
        if status not in {"APPROVED", "REVISE"}:
            status = "REVISE"
        claims = [
            ClaimAudit(
                statement=str(c.get("statement", "")),
                supported=bool(c.get("supported", False)),
                evidence=str(c.get("evidence", "")),
            )
            for c in data.get("claim_checks", [])
            if isinstance(c, dict)
        ]
        unsupported = [str(u) for u in data.get("unsupported_claims", []) if str(u).strip()]
        if unsupported or any(not c.supported for c in claims):
            status = "REVISE"
        return CheckerReport(
            status=status,
            unsupported_claims=unsupported,
            feedback=str(data.get("feedback", "")).strip(),
            claim_checks=claims,
        )
    except json.JSONDecodeError:
        return CheckerReport(
            status="REVISE",
            unsupported_claims=["Could not read the checker reply properly."],
            feedback="Please re-check the draft strictly against the 3 policy sections.",
            claim_checks=[],
        )


class AnswererAgent:
    name = "Answerer Agent"

    def __init__(self, llm: BaseChatModel) -> None:
        self.llm = llm

    def draft(
        self,
        question: str,
        chunks: list[RetrievedChunk],
        *,
        previous_answer: str | None = None,
        checker_feedback: str | None = None,
        conversation_context: str = "",
    ) -> str:
        context_block = format_chunks_for_prompt(chunks)
        parts = [f"Question:\n{question}"]
        if conversation_context and conversation_context != "(No prior conversation.)":
            parts.append(f"Earlier chat (only to understand words like 'it' or 'that'):\n{conversation_context}")
        parts.append(f"Policy sections:\n{context_block}")

        if previous_answer and checker_feedback:
            parts.append(
                f"Previous draft:\n{previous_answer}\n\n"
                f"Checker asked to fix:\n{checker_feedback}\n\n"
                f'Write a fixed, simple answer using only the policy sections above, or reply exactly: "{NOT_FOUND_MESSAGE}"'
            )
        else:
            parts.append(
                f'Write a clear, simple answer using only the policy sections above, or reply exactly: "{NOT_FOUND_MESSAGE}"'
            )

        messages = [
            SystemMessage(content=ANSWERER_SYSTEM_PROMPT),
            HumanMessage(content="\n\n".join(parts)),
        ]
        return _extract_text(self.llm.invoke(messages))


class CheckerAgent:
    name = "Checker Agent"

    def __init__(self, llm: BaseChatModel) -> None:
        self.llm = llm

    def verify(
        self,
        question: str,
        draft_answer: str,
        chunks: list[RetrievedChunk],
    ) -> CheckerReport:
        context_block = format_chunks_for_prompt(chunks)
        prompt = (
            f"Question:\n{question}\n\n"
            f"Policy sections:\n{context_block}\n\n"
            f"Draft answer:\n{draft_answer}\n\n"
            "Check every claim strictly against the policy sections and return JSON only."
        )
        messages = [
            SystemMessage(content=CHECKER_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ]
        return _parse_checker_json(_extract_text(self.llm.invoke(messages)))
