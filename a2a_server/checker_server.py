from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI
from pydantic import BaseModel

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from hr_rag.a2a_protocol import CHECKER_CARD
from hr_rag.agents import CheckerAgent
from hr_rag.llm import get_llm
from hr_rag.tools import RetrievedChunk

app = FastAPI(title="Thunai-HR Assist — Checker A2A Server")


class CheckTaskRequest(BaseModel):
    question: str
    draft_answer: str
    chunks: list[dict]


@app.get("/.well-known/agent.json")
def agent_card():
    return CHECKER_CARD.model_dump()


@app.post("/tasks")
def run_check_task(payload: CheckTaskRequest):
    llm, label = get_llm(role="checker")
    agent = CheckerAgent(llm)
    chunks = [RetrievedChunk(**c) for c in payload.chunks]
    report = agent.verify(payload.question, payload.draft_answer, chunks)
    return {
        "agent": CHECKER_CARD.name,
        "model": label,
        "report": report.model_dump(),
    }
