from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class AgentSkill(BaseModel):

    id: str
    name: str
    description: str
    tags: list[str] = Field(default_factory=list)


class AgentCard(BaseModel):

    name: str
    description: str
    version: str = "1.0.0"
    url: str
    capabilities: dict[str, bool] = Field(
        default_factory=lambda: {"streaming": False, "pushNotifications": False}
    )
    default_input_modes: list[str] = Field(default_factory=lambda: ["text/plain", "application/json"])
    default_output_modes: list[str] = Field(default_factory=lambda: ["text/plain", "application/json"])
    skills: list[AgentSkill] = Field(default_factory=list)


class A2AArtifact(BaseModel):

    name: str
    mime_type: str = "application/json"
    data: dict[str, Any]


class A2AMessage(BaseModel):

    message_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:10])
    task_id: str
    sender: str
    recipient: str
    role: Literal["answerer", "checker", "system"]
    round_number: int
    content: str
    artifacts: list[A2AArtifact] = Field(default_factory=list)
    timestamp: str = Field(default_factory=_utc_now_iso)

    def format_terminal(self) -> str:
        header = f"[Round {self.round_number}] {self.sender} → {self.recipient}"
        border = "-" * max(len(header), 60)
        return f"{border}\n{header}\n{border}\n{self.content.strip()}\n"


class A2ATask(BaseModel):

    task_id: str = Field(default_factory=lambda: f"task-{uuid.uuid4().hex[:8]}")
    question: str
    status: Literal["submitted", "working", "completed", "not_found", "max_rounds_reached"] = "submitted"
    rounds_used: int = 0
    messages: list[A2AMessage] = Field(default_factory=list)
    artifacts: list[A2AArtifact] = Field(default_factory=list)

    def add_message(
        self,
        *,
        sender: str,
        recipient: str,
        role: Literal["answerer", "checker", "system"],
        round_number: int,
        content: str,
        artifacts: list[A2AArtifact] | None = None,
    ) -> A2AMessage:
        msg = A2AMessage(
            task_id=self.task_id,
            sender=sender,
            recipient=recipient,
            role=role,
            round_number=round_number,
            content=content,
            artifacts=artifacts or [],
        )
        self.messages.append(msg)
        return msg


ANSWERER_CARD = AgentCard(
    name="Answerer Agent",
    description=(
        "Retrieves the top 3 relevant HR policy chunks and writes grounded answers "
        "with explicit [Page X, Section Y] citations. Revises drafts based on Checker feedback."
    ),
    url="http://127.0.0.1:8001",
    skills=[
        AgentSkill(
            id="policy-qa",
            name="Grounded HR Policy Answering",
            description="Answers employee leave questions strictly from retrieved policy chunks.",
            tags=["rag", "hr-policy", "citations"],
        ),
        AgentSkill(
            id="answer-revision",
            name="Evidence-Guided Revision",
            description="Revises a draft answer when the Checker flags unsupported claims.",
            tags=["a2a", "self-correction"],
        ),
    ],
)

CHECKER_CARD = AgentCard(
    name="Checker Agent",
    description=(
        "Audits every factual statement in the Answerer Agent's draft against the exact same "
        "3 retrieved policy chunks. Approves supported answers or sends targeted revision feedback."
    ),
    url="http://127.0.0.1:8002",
    skills=[
        AgentSkill(
            id="claim-verification",
            name="Statement-by-Statement Fact Audit",
            description="Verifies each claim against retrieved chunks to prevent hallucination.",
            tags=["verification", "guardrails", "a2a"],
        ),
    ],
)
