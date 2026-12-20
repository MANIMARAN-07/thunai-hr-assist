from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI
from pydantic import BaseModel

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from hr_rag.a2a_protocol import ANSWERER_CARD
from hr_rag.agents import AnswererAgent
from hr_rag.llm import get_llm
from hr_rag.tools import RetrievedChunk

app = FastAPI(title="Thunai-HR Assist — Answerer A2A Server")


class AnswerTaskRequest(BaseModel):
    question: str
    chunks: list[dict]
    previous_answer: str | None = None
    checker_feedback: str | None = None


@app.get("/.well-known/agent.json")
def agent_card():
    return ANSWERER_CARD.model_dump()


@app.post("/tasks")
def run_answer_task(payload: AnswerTaskRequest):
    llm, label = get_llm(role="answerer")
    agent = AnswererAgent(llm)
    chunks = [RetrievedChunk(**c) for c in payload.chunks]
    draft = agent.draft(
        payload.question,
        chunks,
        previous_answer=payload.previous_answer,
        checker_feedback=payload.checker_feedback,
    )
    return {
        "agent": ANSWERER_CARD.name,
        "model": label,
        "answer": draft,
    }
