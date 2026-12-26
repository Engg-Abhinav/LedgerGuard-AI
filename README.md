# LedgerGuard AI

[![Live Demo](https://img.shields.io/badge/Live%20Demo-ai--ledgerguard.streamlit.app-0EA5E9?style=for-the-badge&logo=streamlit&logoColor=white)](https://ai-ledgerguard.streamlit.app/)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![LangGraph 1.2+](https://img.shields.io/badge/LangGraph-1.2%2B-6366F1?style=for-the-badge)](https://langchain-ai.github.io/langgraph/)
[![FAISS 768d RAG](https://img.shields.io/badge/FAISS-768d%20RAG-10B981?style=for-the-badge)](https://github.com/facebookresearch/faiss)
[![LangSmith Evals](https://img.shields.io/badge/LangSmith%20Evals-12%2F12%20(100%25)-22C55E?style=for-the-badge)](https://aws.smith.langchain.com/o/352a12ca-9d8e-4900-b7c9-18bd64eba006/projects/p/c32d5719-f939-40db-a9d2-43befc1ad0b6)
[![Citation Groundedness](https://img.shields.io/badge/Citation%20Groundedness-100%25-38BDF8?style=for-the-badge)](evals/eval_results.json)

**Autonomous Bank Statement Leak & Fee-Dispute Agent** built with **LangGraph, LangChain, FAISS Policy RAG, SQLite Long-Term Memory, LangSmith, Pydantic v2, and Streamlit**.

> ### 🚀 Live Demo — Try It in 30 Seconds
> **Open:** **[https://ai-ledgerguard.streamlit.app/](https://ai-ledgerguard.streamlit.app/)**
>
> 1. Click **Load Month 1 Baseline** → **Run Statement Audit** *(saves 16 clean recurring baselines in SQLite)*.
> 2. Click **Load Month 2 Anomaly Statement** → **Run Statement Audit** *(pauses at LangGraph `interrupt()` with 4 flagged anomalies, including the silent `+25.25%` `CLOUDSTORAGE` hike)*.
> 3. **Approve / Edit / Reject** items → **Resume & Draft Approved Disputes** *(generates clause-cited `RBI-3.1` email drafts ready to copy or download as `.txt`)*.

---

## Problem & Solution

Most individuals lose money silently to duplicate payment-gateway retries, unnotified subscription price hikes, returning "zombie" charges, and waivable bank penalties (minimum balance fees, erroneous forex/DCC markups). Standard LLM chatbots hallucinate arithmetic, forget prior months, fabricate refund rules, and act without approval.

**LedgerGuard AI** pairs deterministic financial math with policy-grounded agentic orchestration:
1. **Deterministic Pandas Parsing:** 100% of CSV parsing, merchant normalization, 48-hour duplicate detection, and percentage-hike math runs in Pandas — zero LLM arithmetic.
2. **Cross-Session SQLite Long-Term Memory:** Tracks monthly normalized recurring baselines per user to catch silent `>10%` subscription hikes and dormant zombie charges.
3. **Policy-Grounded FAISS RAG:** Indexes bank fee schedules and RBI guidelines with `gemini-embedding-2-preview` (`768d`) so every eligibility verdict cites a verbatim policy clause and source document.
4. **Human-in-the-Loop (`interrupt()`):** Pauses cleanly via persistent `SqliteSaver` checkpoints before drafting any dispute email, requiring explicit **Approve / Edit / Reject** decisions.
5. **Resilience & Observability:** End-to-end LangSmith tracing (`LedgerGuard-AI-Prod`), automatic **Gemini → Groq** failover (`429`/`503`/`504`/`404`/timeout), strict `max_retries=1` RAG rewrite cap, and a 12-case offline evaluation suite.

---

## Interface Showcase

Built as a full-width, dark-mode **5-Page Executive Fintech Interface** featuring a glassmorphic top navigation bar, floating `⚙ Workspace` popover, and a dual-layer animated aurora + cursor-interactive HTML5 `<canvas>` constellation background.

### 1. Home — Executive Command Center
*Glassmorphic top navbar, live interactive constellation background, hero banner, real-time KPI cards, and 5-node pipeline overview.*
![Home Command Center](docs/screenshots/01_home_command_center.png)

### 2. Audit Studio — Human-in-the-Loop Approval Gate (`interrupt()`)
*Month 2 audit paused safely at `SqliteSaver` with 4 flagged anomalies, cited policy clauses, verbatim quotes, and Approve / Edit / Reject controls.*
![Audit Studio HITL Approval Gate](docs/screenshots/02_audit_hitl_gate.png)

### 3. Memory Vault — SQLite Recurring Baselines
*Cross-session merchant tracking with search filtering, baseline KPI cards, and sorted Altair spending breakdown.*
![Memory Vault](docs/screenshots/03_memory_vault.png)

### 4. Policy KB — Live 768d FAISS RAG Search
*Interactive policy explorer with preset chips returning ranked clause matches, source metadata, and L2 similarity scores.*
![Policy Knowledge Base RAG Search](docs/screenshots/04_policy_rag_search.png)

### 5. Telemetry & Evals — LangSmith Observability & Benchmarks
*Live session provider/latency telemetry alongside the verified 12/12 Phase 5 evaluation benchmark with `st.pills` filters.*
![Telemetry & Evals Dashboard](docs/screenshots/05_telemetry_evals.png)

---

## 5-Page Application Architecture

| Page | Purpose |
| :--- | :--- |
| **Home** | Command center with live workspace KPIs, 5-node pipeline flow, and 30-second guided demo launch. |
| **Audit Studio** | 3-step interactive wizard (`Upload & Preview` → `HITL Approval Gate` → `Dispute Drafts & .txt Export`). |
| **Memory Vault** | Live SQLite recurring baselines table, merchant search, Altair horizontal bar chart, and reset controls. |
| **Policy KB** | Tabbed bank/RBI policy viewer + interactive live 768d FAISS semantic retrieval playground. |
| **Telemetry & Evals** | Provider/failover telemetry, per-node latency chart, and filterable 12-case LangSmith eval dashboard. |

### 5-Node LangGraph Orchestration

```mermaid
flowchart LR
    A["1. parse_and_detect<br/>(Deterministic Pandas)"] --> B["2. compare_long_term_memory<br/>(Read-Only SQLite Recall)"]
    B --> C["3. rag_policy_audit<br/>(FAISS RAG + Pydantic v2)"]
    C -- "low confidence &<br/>retry_count < 1" --> C
    C --> D["4. human_approval_gate<br/>(Pure interrupt + SqliteSaver)"]
    D -- "Command(resume=decisions)<br/>approve / edit" --> E["5. draft_and_persist<br/>(RBI-3.1 Drafts + Memory Update)"]
    D -- "all rejected" --> F((END))
    E --> F
```

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **LLMs & Failover** | `langchain-google-genai` (`gemini-3.8-flash`) → `langchain-groq` (`openai/gpt-oss-120b`, strict `json_schema`) |
| **Embeddings & RAG** | `GoogleGenerativeAIEmbeddings` (`gemini-embedding-2-preview`, 768d) + FAISS local cache |
| **Orchestration & HITL** | `langgraph` + `langgraph-checkpoint-sqlite` (`SqliteSaver`) |
| **Long-Term Memory** | **Neon Serverless Postgres** (`psycopg`) with automatic **Local SQLite** fallback (`recurring_baselines`, `audit_history`, `users`) |
| **Authentication** | **Zero-Cost Multi-User Auth**: Native Google OIDC (`streamlit[auth]` / `st.login`), salted PBKDF2-SHA256 Email/Password accounts, and zero-friction **Guest Demo Mode** |
| **Deterministic Engine** | `pandas` + `pydantic` v2 (`extra="forbid"`) |
| **Observability & Evals** | `langsmith` (`LedgerGuard-AI-Prod` / `LedgerGuard-AI`, `LedgerGuard-AI-Eval-12` dataset) |
| **Frontend** | `streamlit` 5-page Executive Fintech UI (top navbar, Workspace popover, dynamic `<canvas>` background) |

---

## Non-Negotiable Engineering Rules

1. **Deterministic Math Only:** Pandas handles all arithmetic, parsing, merchant normalization, and duplicate detection.
2. **Strict Pydantic v2 Contracts:** Every LLM call uses `.with_structured_output(Schema)`.
3. **Pure `human_approval_gate` Before `interrupt()`:** JSON-serializable payloads only; zero side effects prior to resume.
4. **Hard RAG Retry Cap:** Conditional query-rewrite loop is strictly bounded at `retry_count < 1`.
5. **Zero Committed Secrets:** Local `.env` and production `st.secrets` only; never logged or committed.

---

## Verified Phase 5 Offline Evaluation Metrics

Measured via LangSmith SDK (`evals/run_eval.py`, experiment `ledgerguard-p5-60890f7f`, saved in [`evals/eval_results.json`](evals/eval_results.json)):

| Metric | Result | Target |
| :--- | :---: | :---: |
| **Citation Groundedness** | **100.0%** (12/12) | 100% grounded in FAISS & `data/policies/` |
| **Classification Accuracy** | **100.0%** (12/12) | Exact match on `disputable` / `non_disputable` / `needs_review` |
| **Non-Disputable False Positives** | **0** | 0 |
| **Max RAG Retry Count** | **1** | `<= 1` (`EVAL-01..11`: `0`, ambiguous `EVAL-12`: `1`) |
| **p50 / p95 Latency** | **7,474.6 ms / 19,158.6 ms** | Bounded single-pass + 1 retry |
| **Active Provider / Failover** | **Groq** (`failover_triggered=True`) | Seamless fallback on Gemini `503` spike |
| **Token Usage (12 cases)** | **19,054** (11,908 prompt / 7,146 comp) | Exact leaf LLM spans via SmithDB `runs.query` |

- **LangSmith Experiment:** [View Run in LangSmith](https://aws.smith.langchain.com/o/352a12ca-9d8e-4900-b7c9-18bd64eba006/projects/p/c32d5719-f939-40db-a9d2-43befc1ad0b6)
- **Dataset Comparison:** [Compare `LedgerGuard-AI-Eval-12`](https://aws.smith.langchain.com/o/352a12ca-9d8e-4900-b7c9-18bd64eba006/datasets/e9989805-dbc1-4604-a448-5a747d211fea/compare?selectedSessions=c32d5719-f939-40db-a9d2-43befc1ad0b6)

---

## Local Setup

```powershell
# 1. Create Python 3.12 environment & install dependencies
uv venv --python 3.12 --seed .venv
.venv\Scripts\pip install -r requirements.txt

# 2. Configure local environment secrets
Copy-Item .env.example .env
# Fill in GOOGLE_API_KEY, GROQ_API_KEY, LANGSMITH_API_KEY, LANGSMITH_ENDPOINT, LANGSMITH_PROJECT

# 3. Launch the multi-page Executive Fintech UI
.venv\Scripts\streamlit run app.py
```

### Running CLI Verification & Evaluations

```powershell
.venv\Scripts\python.exe -m src.parser
.venv\Scripts\python.exe -m evals.run_eval
```

---

## Streamlit Community Cloud Deployment

This repository deploys cleanly with zero config changes via `app.py`:
- **Live URL:** [https://ai-ledgerguard.streamlit.app/](https://ai-ledgerguard.streamlit.app/)
- **Schema Reference:** [`neon_schema.sql`](neon_schema.sql) *(auto-created on first connection via `CREATE TABLE IF NOT EXISTS`)*
- **Secrets (TOML):**
  ```toml
  GOOGLE_API_KEY = "your_gemini_api_key"
  GROQ_API_KEY = "your_groq_api_key"
  LANGSMITH_TRACING = "true"
  LANGSMITH_API_KEY = "your_langsmith_api_key"
  LANGSMITH_ENDPOINT = "https://aws.api.smith.langchain.com"
  LANGSMITH_PROJECT = "LedgerGuard-AI-Prod"
  DATABASE_URL = "postgresql://user:password@ep-xxx.neon.tech/neondb?sslmode=require"

  [auth]
  redirect_uri = "https://ai-ledgerguard.streamlit.app/oauth2callback"
  cookie_secret = "replace-with-32+-byte-random-hex-secret"
  client_id = "your-google-oauth-client-id.apps.googleusercontent.com"
  client_secret = "your-google-oauth-client-secret"
  server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
  ```
- **Fallback Storage:** When `DATABASE_URL` is omitted (e.g., local runs), storage automatically routes to `./.data/memory.db` (Windows) or `/tmp/ledgerguard/memory.db` (Linux).
