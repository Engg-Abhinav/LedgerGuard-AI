# LedgerGuard AI — Step-by-Step Build & Deployment Roadmap

## Part 1: Project Setup (Windows + VS Code + Antigravity + Git)

Run these steps once in PowerShell inside VS Code to establish a clean, reproducible environment before starting Phase 1.

### Step 1: Initialize Directory & Git Repo
```powershell
mkdir D:\LedgerGuard-AI
cd D:\LedgerGuard-AI
git init
git branch -M main
```

### Step 2: Create Isolated Python Environment (Python 3.11–3.14)
LangChain 1.5+ requires Python 3.11 through 3.14 (avoid Python 3.15 due to `zstandard` wheel lag).
```powershell
# Option A: Using uv (fastest)
uv venv --python 3.12
.\.venv\Scripts\Activate.ps1

# Option B: Using Anaconda
conda create -n ledgerguard python=3.12 -y
conda activate ledgerguard
```

### Step 3: Install Core Dependencies
Use `langchain-google-genai >= 4.2.4` to ensure batched `embed_documents` calls return one vector per document with Gemini Embedding 2.
```powershell
pip install -U `
  langchain>=1.5.0 `
  langchain-core>=1.6.13 `
  langgraph>=1.2.18 `
  langgraph-checkpoint-sqlite>=3.1.2 `
  langchain-google-genai>=4.6.0 `
  langchain-groq `
  langchain-text-splitters>=1.2.0 `
  langchain-community `
  langsmith>=0.16.4 `
  faiss-cpu `
  pydantic>=2.0 `
  pandas `
  streamlit `
  python-dotenv
```
Freeze clean dependencies afterward: `pip freeze > requirements.txt` (prune Windows-only packages like `pywin32` before cloud deploy).

### Step 4: Configure `.gitignore` and `.env`
Create `.gitignore`:
```text
.env
.streamlit/secrets.toml
.venv/
__pycache__/
*.pyc
*.db
*.sqlite
faiss_index/
```

Create `.env` (never commit this file):
```env
GOOGLE_API_KEY="your_gemini_api_key"
GROQ_API_KEY="your_groq_api_key"

# LangSmith Observability (v2026 standard)
LANGSMITH_TRACING=true
LANGSMITH_API_KEY="your_langsmith_api_key"
LANGSMITH_ENDPOINT="https://api.smith.langchain.com"
LANGSMITH_PROJECT="LedgerGuard-AI"
```
> **Note:** If you connect a named Agent in the LangSmith UI using `LANGSMITH_AGENT_ID` and `LANGSMITH_AGENT_ENVIRONMENT`, remove `LANGSMITH_PROJECT` so the two addressing modes do not conflict. If your LangSmith workspace is in EU or APAC, update `LANGSMITH_ENDPOINT` accordingly.

### Step 5: Seed Tracking Files
Place `BLUEPRINT.md` and `ROADMAP.md` in `D:\LedgerGuard-AI\` and create an empty `AI_LOG.md` with a Phase 1–6 checklist. Instruct your IDE agent to read `BLUEPRINT.md` first and append a short log entry to `AI_LOG.md` at the end of every phase.

---

## Part 2: 6-Phase Build Roadmap

Build strictly in this order. Pass each phase's verification gate before moving to the next.

### Phase 1: Synthetic Data & Policy Knowledge Base
- [ ] Write 3 short, realistic Markdown policy documents in `data/policies/`:
  - `bank_fee_schedule.md`: Minimum balance penalty waivers (e.g., first-time waiver within 30 days), duplicate chargeback timelines, SMS/annual fee rules.
  - `forex_and_card_fees.md`: Dynamic Currency Conversion (DCC) disputes, unauthorized recurring auto-debit cancellations.
  - `chargeback_and_rbi_rules.md`: Required dispute fields (transaction ID, date, amount, clause reference) and bank turnaround SLAs.
- [ ] Create two 15–20 row synthetic CSV statements in `data/sample_statements/`:
  - `month_1_baseline.csv`: Normal salary, groceries, and recurring subscriptions (e.g., Cloud Storage ₹499, Music ₹119, Gym ₹1,500).
  - `month_2_anomalies.csv`: Plant 4 clear test triggers—1 duplicate UPI/card swipe within 24 hours, 1 ₹590 Minimum Balance Fee, 1 forex markup fee, and 1 silent 25% subscription price jump (Cloud Storage jumped to ₹625).
- [ ] **Verification Gate:** Visually inspect both CSVs to ensure dates, amounts, and merchant descriptions are well-formed.

### Phase 2: Contracts, LLM Failover & Deterministic Parser
- [ ] `src/config.py`: Implement dual secret loader (`.env` + `st.secrets`) and OS-safe SQLite directory paths.
- [ ] `src/schemas.py`: Implement Pydantic v2 models (`Transaction`, `FlaggedItem`, `PolicyVerdict`, `DisputeDraft`) and `AuditState` TypedDict.
- [ ] `src/llm_client.py`: Build `get_structured_llm(schema)` instantiating `ChatGoogleGenerativeAI(model="gemini-3.8-flash", temperature=0)` with automatic `try/except` fallback to `ChatGroq(model="openai/gpt-oss-120b", temperature=0)` on `429`, `503`, or `404` errors, logging failover metadata in telemetry.
- [ ] `src/parser.py`: Write pure Pandas logic to standardize date/amount columns, normalize merchant strings with regex, detect 48-hour duplicates, and isolate fee keywords (`FEE`, `CHARGES`, `PENALTY`, `MARKUP`, `GST ON FEE`).
- [ ] **Verification Gate:** Run `python -m src.parser` against `month_2_anomalies.csv` and confirm 100% deterministic detection of planted duplicates and fees before invoking any LLM.

### Phase 3: RAG Policy Retriever & SQLite Long-Term Memory
- [ ] `src/rag.py`:
  - Load `data/policies/*.md` and split with `RecursiveCharacterTextSplitter` (chunk size 500, overlap 80) preserving `source` and `section` metadata.
  - Embed using `GoogleGenerativeAIEmbeddings(model="gemini-embedding-2-preview", output_dimensionality=768)` and build/cache a local FAISS index.
  - Expose `retrieve_policy_clauses(query, k=3)` returning formatted chunks with exact source tags.
- [ ] `src/memory.py`:
  - Initialize SQLite table `recurring_baselines(user_id, merchant, avg_amount, last_seen_date, occurrence_count)`.
  - Implement `detect_memory_anomalies(user_id, transactions)` to flag price jumps > 10% vs. historical baseline.
  - Implement `update_baselines(user_id, transactions)` to persist new baselines after an audit completes.
- [ ] **Verification Gate:** Load Month 1 into SQLite memory, run Month 2 comparison, and verify the ₹499 -> ₹625 Cloud Storage hike is caught automatically.

### Phase 4: LangGraph Orchestrator + HITL `interrupt()`
- [ ] `src/graph.py`:
  - Wire the 5 nodes: `parse_and_detect` -> `compare_long_term_memory` -> `rag_policy_audit` -> `human_approval_gate` -> `draft_and_persist`.
  - Attach `SqliteSaver` (`langgraph.checkpoint.sqlite`) so paused approval threads survive browser refreshes and restarts.
  - In `human_approval_gate`, call `decision = interrupt(payload)` with a strictly JSON-serializable payload. Route to `draft_and_persist` if at least one item is approved, or end cleanly if all are rejected.
- [ ] **Verification Gate:** Run a 2-step CLI test: invoke graph with a `thread_id`, verify it halts at `__interrupt__` with zero emails drafted, then call `graph.invoke(Command(resume=...), config)` and confirm only approved items produce dispute drafts.

### Phase 5: LangSmith Observability & Offline Eval Suite
- [ ] Run 2–3 end-to-end audits and inspect the LangSmith trace tree to verify every LangGraph node, RAG retrieval span, and LLM call appears under one parent trace.
- [ ] Create `evals/test_cases.json` with 12 ground-truth scenarios (disputable duplicate charge, non-disputable annual fee outside 90-day window, ambiguous merchant name requiring retry, etc.).
- [ ] Write `evals/run_eval.py` using the `langsmith` SDK to evaluate:
  1.  **Citation Groundedness:** Every disputable verdict cites a real policy clause returned by FAISS.
  2.  **Dispute Classification Accuracy:** Avoids falsely advising users to dispute non-refundable fees.
  3.  **Loop & Latency Bound:** Confirms `retry_count <= 1` and logs p95 latency + token cost per statement.
- [ ] Save eval metrics/screenshots for your `README.md` and resume bullets.

### Phase 6: 3-Step Streamlit Wizard (`app.py`)
- [ ] **Step 1 — Upload Statement:** Drag-and-drop CSV uploader plus **two 1-click sample buttons** (*"Load Month 1 Baseline"* and *"Load Month 2 Anomaly Statement"*) so recruiters can test cross-session memory in 30 seconds.
- [ ] **Step 2 — Live Audit & Approval Gate:** Runs the graph up to `interrupt()`, displays deterministic leak metrics (Total Leaks Found, Disputable Amount in ₹), shows each flagged item with its cited policy clause, and renders **Approve / Reject checkboxes** plus a **"Resume & Draft Approved Disputes"** button (`Command(resume=...)`).
- [ ] **Step 3 — Dispute Drafts & Telemetry:** Displays copyable formal dispute emails, updated Long-Term Memory baseline table, active LLM provider / failover badge, and a trace summary card.
- [ ] Add a **"Reset Demo Memory"** button in the sidebar so visitors can cleanly replay the Month 1 -> Month 2 flow.

---

## Part 3: Deployment (GitHub + Streamlit Community Cloud)

### Step 1: Dual Secret Loader (`src/config.py`)
Bridge Streamlit Cloud secrets into environment variables at startup so LangChain and LangSmith read them automatically:
```python
import os
import streamlit as st
from dotenv import load_dotenv

def load_secrets() -> None:
    load_dotenv()
    keys = [
        "GOOGLE_API_KEY",
        "GROQ_API_KEY",
        "LANGSMITH_TRACING",
        "LANGSMITH_API_KEY",
        "LANGSMITH_ENDPOINT",
        "LANGSMITH_PROJECT",
    ]
    for key in keys:
        if not os.getenv(key) and key in st.secrets:
            os.environ[key] = str(st.secrets[key])
```

### Step 2: Cloud-Safe SQLite Path
Streamlit Community Cloud runs on ephemeral containers. Store `checkpoints.db` and `memory.db` in a writable path (`/tmp/ledgerguard/` on Linux cloud, `./.data/` on Windows).

### Step 3: Push to GitHub
```powershell
git status  # Verify .env and *.db are NOT listed
git add .
git commit -m "feat: v1 LedgerGuard AI with LangGraph HITL, RAG, memory, and LangSmith"
git remote add origin https://github.com/Engg-Abhinav/LedgerGuard-AI.git
git push -u origin main
```

### Step 4: Deploy on Streamlit Community Cloud
1.  Go to **share.streamlit.io** -> **Create app** -> select your `LedgerGuard-AI` repository, branch `main`, and main file `app.py`.
2.  Open **Advanced settings** -> **Secrets** and paste your keys in TOML format:
    ```toml
    GOOGLE_API_KEY = "your_gemini_api_key"
    GROQ_API_KEY = "your_groq_api_key"
    LANGSMITH_TRACING = "true"
    LANGSMITH_API_KEY = "your_langsmith_api_key"
    LANGSMITH_ENDPOINT = "https://api.smith.langchain.com"
    LANGSMITH_PROJECT = "LedgerGuard-AI-Prod"
    ```
3.  Click **Save** and **Deploy**.
4.  **Production Smoke Test:** Open the live `.streamlit.app` URL -> run Month 1 Baseline -> run Month 2 Anomaly Statement -> approve 2 disputes -> confirm the paused-and-resumed trace appears in your `LedgerGuard-AI-Prod` project in LangSmith.

---

## Part 4: Resume Framing (Post-Deployment)
*   **LedgerGuard AI — Autonomous Bank Statement & Fee-Dispute Agent** *(LangGraph, LangChain, RAG, LangSmith, Pydantic v2, Streamlit)*
*   Built a 5-node stateful LangGraph agent combining deterministic Pandas anomaly detection with FAISS policy RAG to audit statements for duplicate charges, hidden subscription hikes, and disputable bank fees.
*   Engineered cross-session SQLite long-term memory and persistent `SqliteSaver` Human-in-the-Loop `interrupt()` checkpoints so no dispute action executes without explicit user approval.
*   Instrumented end-to-end LangSmith tracing, automated Gemini-to-Groq cross-provider failover, and a 12-case offline evaluation suite verifying clause citation groundedness and bounded retry loops.