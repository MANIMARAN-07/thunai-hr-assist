# Thunai-HR Assist

HR policy assistant built for **Fuzionest Private Limited — Internship Task 2**.

- **Live App:** https://thunai-hr-assist.streamlit.app/
- **Video Explanation:** https://drive.google.com/file/d/1LZAHhbSb16DnuDpjd-6dTZSFGMWEFvFM/view?usp=drivesdk

Two AI agents communicate using lightweight Agent-to-Agent (A2A) messages to answer employee HR policy questions with verifiable sources:
- **Agent 1 (Answerer)** retrieves the top 3 matching sections from ChromaDB and drafts a clear answer using only those sections.
- **Agent 2 (Checker)** audits every factual claim against the exact same 3 sections and requests revisions (up to 2 rounds) if anything is unsupported.
- If the policy does not contain the answer, it says so clearly instead of guessing.

All answers are grounded in a 4-page public HR policy stored at [`data/hr_leave_policy.md`](data/hr_leave_policy.md), taken from the **Wednesday Solutions — Employee Handbook** (Holiday List updated to 2027 dates):
- Leave Policy: https://github.com/Wednesday-Solutions/Wednesday-Playbook/blob/master/employee-handbook/how-we-work/leave-policy.md
- Paid Time Off: https://github.com/Wednesday-Solutions/Wednesday-Playbook/blob/master/employee-handbook/benefits-and-perks/paid-time-off.md
- Holiday List: https://github.com/Wednesday-Solutions/Wednesday-Playbook/blob/master/employee-handbook/benefits-and-perks/holiday-list.md

## Tech Stack

- **Python:** 3.12 (`uv`)
- **RAG:** LangChain (`langchain-core`, `langchain-community`, `langchain-text-splitters`, `langchain-groq`)
- **Embeddings:** `sentence-transformers/all-MiniLM-L6-v2` (free, local CPU)
- **Vector Store:** ChromaDB (`./chroma_db`)
- **LLM:** Groq free tier (`openai/gpt-oss-120b`, `temperature=0.0`)
- **UI:** Streamlit (`app.py`, `src/thunai_ui/`)
- **A2A Servers:** FastAPI + Uvicorn (`a2a_server/`)
- **Tests:** pytest (`tests/test_smoke.py`)

## How It Works

1. **Load** (`document_loader.py`) — Reads `data/hr_leave_policy.md` with `page` and `section` metadata.
2. **Split** (`splitter.py`) — `RecursiveCharacterTextSplitter` (`chunk_size=950`, `chunk_overlap=120`) produces **10 clean chunks**.
3. **Embed & Store** (`embeddings.py`, `vector_store.py`) — Saves vectors and citations locally in ChromaDB.
4. **Retrieve** (`tools.py`) — Fetches the top 3 chunks (`k=3`) once per question so both agents check the same evidence.
5. **A2A Check** (`a2a_protocol.py`, `agents.py`, `pipeline.py`) — Answerer drafts; Checker audits in strict JSON (`APPROVED` / `REVISE`, max 2 rounds). Both CLI and UI display the full conversation, final answer, and sources.

## Project Structure

```text
├── .env.example
├── .gitignore
├── .python-version
├── .streamlit/config.toml
├── a2a_server/              FastAPI A2A endpoints (:8001, :8002)
├── data/hr_leave_policy.md  4-page HR leave policy
├── notebooks/               Part 1 research & Part 2 A2A demo notebooks
├── src/
│   ├── hr_rag/              RAG backend & two-agent A2A pipeline
│   ├── thunai_hr_assist/    Package entry hint
│   └── thunai_ui/           Streamlit editorial UI
├── tests/test_smoke.py      4 offline smoke tests
├── app.py                   Streamlit web app
├── main.py                  CLI (--check, --ingest, --ask, --demo)
├── pyproject.toml
├── requirements.txt
└── uv.lock
```

## Run Locally

```powershell
uv sync
Copy-Item .env.example .env          # add your GROQ_API_KEY
uv run python main.py --check
uv run python main.py --ingest
uv run python main.py --demo         # full 3-question A2A transcript
uv run python main.py --ask "How many days of Annual Leave can I carry forward?"
uv run streamlit run app.py
uv run pytest tests/test_smoke.py -v
```

## Demo Questions

1. **Annual Leave:** *"How many days of Annual Leave can I carry forward, and when am I allowed to encash it?"*
2. **Maternity Leave:** *"Who is eligible for Maternity Leave, and how many weeks are granted for the first two children vs. subsequent children?"*
3. **Unanswerable:** *"Does the company reimburse gym membership?"*
