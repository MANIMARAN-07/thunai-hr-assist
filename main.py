from __future__ import annotations

import argparse
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from hr_rag.config import get_settings
from hr_rag.llm import MissingAPIKeyError, list_groq_models
from hr_rag.pipeline import PolicyRAGPipeline
from hr_rag.vector_store import ingest_policy

DEMO_QUESTIONS: list[str] = [
    "How many days of Annual Leave can I carry forward, and when am I allowed to encash it?",
    "Who is eligible for Maternity Leave, and how many weeks are granted for the first two children vs. subsequent children?",
    "Does the company offer a monthly gym membership or work-from-home internet reimbursement?",
]


def _run_ingest() -> None:
    cfg = get_settings()
    print(f"Loading policy from: {cfg.policy_path}")
    print(f"Embedding provider : {cfg.embedding_provider} ({cfg.embedding_model})")
    print(f"Chunking           : RecursiveCharacterTextSplitter (size={cfg.chunk_size}, overlap={cfg.chunk_overlap})")
    num_sections, num_chunks, _ = ingest_policy(cfg, reset=True)
    print(f"Done! Stored {num_chunks} chunks (from {num_sections} sections) in ChromaDB -> {cfg.chroma_dir}")


def _run_check() -> None:
    cfg = get_settings()
    print("Configuration Snapshot (secrets masked):")
    for key, val in cfg.masked_summary().items():
        print(f"  {key}: {val}")
    if cfg.groq_api_key:
        models = list_groq_models(cfg.groq_api_key)
        print(f"Live Groq models detected ({len(models)}): {', '.join(models[:10])}")


def _run_questions(questions: list[str]) -> None:
    pipeline = PolicyRAGPipeline()
    for idx, q in enumerate(questions, start=1):
        print(f"\n>>> DEMO QUESTION {idx}/{len(questions)}")
        result = pipeline.ask(q)
        print(result.format_full_output())


def _run_interactive() -> None:
    pipeline = PolicyRAGPipeline()
    print("Thunai-HR Assist — CLI Mode (type 'exit' to quit)\n")
    while True:
        try:
            question = input("Ask HR Policy > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        if not question or question.lower() in {"exit", "quit", "q"}:
            print("Goodbye!")
            break
        result = pipeline.ask(question)
        print("\n" + result.format_full_output() + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Thunai-HR Assist — Task 2 HR Policy RAG + A2A Verification")
    parser.add_argument("--ingest", action="store_true", help="Ingest data/hr_leave_policy.md into ChromaDB")
    parser.add_argument("--demo", action="store_true", help="Run 3 demo questions (including 1 unanswerable)")
    parser.add_argument("--ask", type=str, help="Ask a single policy question")
    parser.add_argument("--check", action="store_true", help="Inspect masked config and live Groq models")
    args = parser.parse_args()

    try:
        if args.check:
            _run_check()
        elif args.ingest:
            _run_ingest()
        elif args.demo:
            _run_questions(DEMO_QUESTIONS)
        elif args.ask:
            _run_questions([args.ask])
        else:
            _run_interactive()
    except (MissingAPIKeyError, FileNotFoundError) as exc:
        print(f"\n[SETUP NEEDED]\n{exc}\n", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
