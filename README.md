# Thunai-HR Assist

HR policy assistant built for **Fuzionest Private Limited — Internship Task 2**.

**Live App:** https://thunai-hr-assist.streamlit.app/  
**Demo Link:** 

Two AI agents communicate using lightweight Agent-to-Agent (A2A) messages to answer employee HR policy questions with verifiable sources:
- **Agent 1 (Answerer)** retrieves the top 3 matching sections from ChromaDB and drafts a clear answer using only those sections.
- **Agent 2 (Checker)** audits every factual claim against the exact same 3 sections and requests revisions (up to 2 rounds) if anything is unsupported.
- If the policy does not contain the answer, the assistant states that clearly instead of guessing.

All answers are grounded in a 4-page public HR policy stored at [`data/hr_leave_policy.md`](data/hr_leave_policy.md), taken from the **Wednesday Solutions — Employee Handbook** (with the Holiday List updated to 2027 dates):
- Leave Policy: https://github.com/Wednesday-Solutions/Wednesday-Playbook/blob/master/employee-handbook/how-we-work/leave-policy.md
- Paid Time Off: https://github.com/Wednesday-Solutions/Wednesday-Playbook/blob/master/employee-handbook/benefits-and-perks/paid-time-off.md
- Holiday List: https://github.com/Wednesday-Solutions/Wednesday-Playbook/blob/master/employee-handbook/benefits-and-perks/holiday-list.md

## Tech Stack

- **Python:** 3.12 (`uv` package manager)
- **RAG Framework:** LangChain (`langchain-core`, `langchain-community`, `langchain-text-splitters`, `langchain-groq`)
- **Embeddings:** `sentence-transformers/all-MiniLM-L6-v2` (free, local CPU)
- **Vector Store:** ChromaDB (`./chroma_db`, persistent local storage)
- **LLM:** Groq free tier (`openai/gpt-oss-120b`, `temperature=0.0`)
- **Web UI:** Streamlit (`app.py`, `src/thunai_ui/`, Newsreader serif theme)
- **A2A Servers:** FastAPI + Uvicorn (`a2a_server/`)
- **Tests:** pytest (`tests/test_smoke.py`)

## How It Works

1. **Load (`src/hr_rag/document_loader.py`)** — Reads `data/hr_leave_policy.md` with `TextLoader` and attaches `page` and `section` metadata from the page markers and headings.
2. **Split (`src/hr_rag/splitter.py`)** — Uses `RecursiveCharacterTextSplitter` (`chunk_size=950`, `chunk_overlap=120`) and skips the attribution header, producing **10 clean chunks** so rules like Maternity Leave and the 2027 Holiday List stay intact.
3. **Embed & Store (`src/hr_rag/embeddings.py`, `vector_store.py`)** — Embeds chunks with `all-MiniLM-L6-v2` and saves vectors and citations locally in ChromaDB (`./chroma_db`).
4. **Retrieve (`src/hr_rag/tools.py`)** — Fetches the top 3 chunks (`k=3`) once per question so both agents inspect the exact same evidence.
5. **Two-Agent A2A Loop (`src/hr_rag/a2a_protocol.py`, `agents.py`, `pipeline.py`)** — Agent 1 drafts; Agent 2 returns strict JSON (`APPROVED` or `REVISE` with claim-by-claim checks and feedback). Both the CLI (`main.py --demo`) and UI (`A2A check`) display the full conversation, final answer, and sources.

## Project Structure

```text
├── .env.example                 Safe default environment template (no keys)
├── .gitignore                   Excludes .env, chroma_db/, .venv/, caches, raw files
├── .python-version              Pinned Python version (3.12)
├── .streamlit/
│   └── config.toml              Theme (warm ivory / forest green / serif) & minimal toolbar
├── a2a_server/
│   ├── __init__.py
│   ├── answerer_server.py       FastAPI A2A server for Agent 1 (:8001)
│   └── checker_server.py        FastAPI A2A server for Agent 2 (:8002)
├── data/
│   └── hr_leave_policy.md       4-page compiled HR leave policy
├── notebooks/
│   ├── 01_part1_data_ingestion_and_research.ipynb
│   └── 02_part2_retrieval_and_a2a_demo.ipynb
├── src/
│   ├── hr_rag/
│   │   ├── __init__.py
│   │   ├── a2a_protocol.py      AgentCard, A2AMessage, A2AArtifact, A2ATask schemas
│   │   ├── agents.py            AnswererAgent, CheckerAgent & JSON verification parser
│   │   ├── config.py            Settings loader (.env + Streamlit secrets fallback)
│   │   ├── document_loader.py   Markdown loader with page/section metadata
│   │   ├── embeddings.py        Local MiniLM embeddings
│   │   ├── llm.py               Groq LLM wrapper
│   │   ├── memory.py            Conversation memory (System/Human/AI messages)
│   │   ├── pipeline.py          End-to-end RAG + A2A orchestration
│   │   ├── splitter.py          Recursive heading splitter (950 / 120)
│   │   ├── tools.py             Top-k retrieval helper & LangChain @tool wrapper
│   │   └── vector_store.py      ChromaDB build, load, ingest & search
│   ├── thunai_hr_assist/
│   │   └── __init__.py          Package entry hint
│   └── thunai_ui/
│       ├── __init__.py
│       ├── components.py        Sidebar, message layout & A2A check viewer
│       ├── policies.py          Policy Library document catalog & reader content
│       ├── screens.py           Ask HR, Policy Library, Policy Detail, Conversations
│       ├── state.py             Session state & conversation history helpers
│       └── tokens.py            Editorial design tokens & Newsreader CSS
├── tests/
│   └── test_smoke.py            4 offline unit tests (metadata, A2A loop, refusal)
├── app.py                       Streamlit web app (auto-ingests ChromaDB if missing)
├── main.py                      CLI runner (--check, --ingest, --ask, --demo)
├── pyproject.toml               Project metadata & dependencies (uv)
├── requirements.txt             Lean CPU-only PyTorch requirements for Streamlit Cloud
├── uv.lock                      Locked dependency versions
└── README.md
```

## Run Locally

1. **Install dependencies**
```powershell
uv python install 3.12
uv sync
```

2. **Add your Groq API key**
```powershell
Copy-Item .env.example .env
```
Add your `GROQ_API_KEY` (https://console.groq.com/keys) inside `.env`.

Verify setup:
```powershell
uv run python main.py --check
```

3. **Build the ChromaDB index**
```powershell
uv run python main.py --ingest
```

4. **Run the CLI demo (full A2A transcript + final answer + sources)**
```powershell
uv run python main.py --demo
```
To test just one question directly in the terminal instead of all 3:
```powershell
uv run python main.py --ask "How many days of Annual Leave can I carry forward?"
```

5. **Run the web UI**
```powershell
uv run streamlit run app.py
```

6. **Run offline tests**
```powershell
uv run pytest tests/test_smoke.py -v
```

## Deploy on Streamlit Community Cloud

1. Push this repository to GitHub (`.env`, `chroma_db/`, `.venv/`, and raw policy downloads are already ignored).
2. On https://share.streamlit.io, select **Repository:** `MANIMARAN-07/thunai-hr-assist`, **Branch:** `main`, **Main file path:** `app.py`, **Python:** `3.12`.
3. Add `GROQ_API_KEY = "your_key_here"` under **Advanced settings → Secrets** (plus any overrides from `.env.example`).
4. Click **Deploy**. `requirements.txt` installs CPU-only PyTorch, and `app.py` automatically builds the ChromaDB index once on first startup.

## Demo Questions

1. **Annual Leave (answerable):** *"How many days of Annual Leave can I carry forward, and when am I allowed to encash it?"*
2. **Maternity Leave (answerable):** *"Who is eligible for Maternity Leave, and how many weeks are granted for the first two children vs. subsequent children?"*
3. **Unanswerable check:** *"Does the company reimburse gym membership?"*
