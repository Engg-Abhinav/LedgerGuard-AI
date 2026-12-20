# LedgerGuard AI — Session Flight Log (`AI_LOG.md`)

> Always read the **last logged entry** at the start of a new task, and append a new plain-English entry after running verification checks at the end of every task.

## Build Phase Checklist

- [x] **Phase 0:** Workspace Bootstrap, AI Context Setup & Environment Verification
- [ ] **Phase 1:** Synthetic Data & Policy Knowledge Base (`data/policies/*.md`, `data/sample_statements/*.csv`)
- [ ] **Phase 2:** Contracts, LLM Failover & Deterministic Parser (`src/config.py`, `src/schemas.py`, `src/llm_client.py`, `src/parser.py`)
- [ ] **Phase 3:** RAG Policy Retriever & SQLite Long-Term Memory (`src/rag.py`, `src/memory.py`)
- [ ] **Phase 4:** LangGraph Orchestrator + HITL `interrupt()` (`src/graph.py`)
- [ ] **Phase 5:** LangSmith Observability & Offline Eval Suite (`evals/test_cases.json`, `evals/run_eval.py`)
- [ ] **Phase 6:** 3-Step Streamlit Wizard & Deployment (`app.py`, `requirements.txt`, Streamlit Community Cloud)

---

## [Step 00 — Project Setup & Bootstrap]

- **Date:** 2026-12-21
- **Status:** PASS — Ready for Phase 1

### What Was Done
I synced on the workspace blueprint (`ledgerguard_ai_blueprint.md`) and roadmap (`ledgerguard_ai_roadmap.md`), set up the core project structure, locked in permanent engineering rules, and verified a clean Python 3.12 environment:

- **Created `.gitignore`:** Ignores `.env`, `.streamlit/secrets.toml`, `.venv/`, `__pycache__/`, `*.pyc`, `*.db`, `*.sqlite`, `.data/`, and `faiss_index/`.
- **Created `.env.example`:** Blank placeholder template for `GOOGLE_API_KEY`, `GROQ_API_KEY`, `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_ENDPOINT`, and `LANGSMITH_PROJECT`.
- **Created project folders:** `data/policies/`, `data/sample_statements/`, `src/` (with empty `src/__init__.py`), and `evals/`.
- **Created `AGENTS.md`:** Captures all 5 non-negotiable engineering rules, the 5-node LangGraph architecture, dual secret loading, cloud-safe SQLite paths, the Gemini-to-Groq automatic failover + alert rule, and the mandatory `AI_LOG.md` context protocol.
- **Created Python 3.12 virtual environment (`.venv/`) and installed dependencies:** Used `uv venv --python 3.12 --seed .venv` and installed 92 packages matching all Phase 0 requirements from the roadmap (including `langchain==1.7.0`, `langchain-core==1.9.5`, `langgraph==1.3.5`, `langgraph-checkpoint-sqlite==3.2.0`, `langchain-google-genai==4.6.0`, `langchain-groq==1.2.1`, `langchain-text-splitters==1.2.0`, `langchain-community==0.4.2`, `langsmith==0.18.0`, `faiss-cpu==1.16.1`, `pydantic==2.14.4`, `pandas==3.1.2`, `streamlit==1.68.0`, `python-dotenv==1.2.4`).
- **Created `AI_LOG.md`:** Added the Phase 0–6 checklist and this bootstrap entry.

### Verification Commands & Results
1. **Python version** — `.venv\Scripts\python.exe --version`
   - Result: **PASS** — `Python 3.12.1`
2. **Core package import check** — Imported all 11 required modules inside `.venv\Scripts\python.exe`:
   - Result: **PASS** (exit code 0)
   - `langchain: OK (1.7.0)`
   - `langgraph: OK (imported)`
   - `langgraph.checkpoint.sqlite: OK (imported)`
   - `langchain_google_genai: OK (4.6.0)`
   - `langchain_groq: OK (1.2.1)`
   - `faiss: OK (1.16.1)`
   - `pydantic: OK (2.14.4)`
   - `pandas: OK (3.1.2)`
   - `streamlit: OK (1.68.0)`
   - `langsmith: OK (0.18.0)`
   - `dotenv: OK (imported)`
3. **Local `.env` presence check** — Verified file exists and keys are non-empty via `python-dotenv` (printed booleans only, no secret values):
   - Result: **PASS**
   - `.env exists: True`
   - `GOOGLE_API_KEY: True`
   - `GROQ_API_KEY: True`
   - `LANGSMITH_API_KEY: True`
4. **Git ignore check** — `git status` and `git check-ignore -v .env .venv/`
   - Result: **PASS** — Both `.env` (`.gitignore:1:.env`) and `.venv/` (`.gitignore:3:.venv/`) are ignored and untracked.
5. **Commit & push** — Staged safe Phase 0 files on branch `main`, committed as `chore: phase 0 workspace bootstrap, agents rules, and AI_LOG`, and pushed to `origin main`. (Verified via the final Phase 0 git check immediately following this log entry.)

### Issues, Deviations & Decisions
- **Doc filename note:** Master Prompt #0 referred to `BLUEPRINT.md` and `ROADMAP.md`, while the workspace contains `ledgerguard_ai_blueprint.md` and `ledgerguard_ai_roadmap.md`. Both existing files were kept untouched (not renamed) and referenced by their exact filenames in `AGENTS.md` and this log.
- **Empty directories in Git:** `data/policies/`, `data/sample_statements/`, and `evals/` exist locally and will be tracked by Git automatically once populated in Phases 1 and 5 (no unsolicited `.gitkeep` files added).
- **PowerShell/uv notes:** Added `--seed` to `uv venv` so `pip` is also available in `.venv`, and used `--link-mode=copy` during `uv pip install` to avoid cross-filesystem hardlink warnings. The first one-liner import probe hit a PowerShell quote-escaping syntax error and was re-run cleanly via a here-string piped to `.venv\Scripts\python.exe -`.

### Exact Next Step
Start **Phase 1 — Synthetic Data & Policy Knowledge Base**: create the 3 policy Markdown files in `data/policies/` (`bank_fee_schedule.md`, `forex_and_card_fees.md`, `chargeback_and_rbi_rules.md`) and the 2 synthetic CSV statements in `data/sample_statements/` (`month_1_baseline.csv`, `month_2_anomalies.csv`), then inspect and verify all planted test triggers before moving to Phase 2.
