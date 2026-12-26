# LedgerGuard AI

[![Live App](https://img.shields.io/badge/Live%20App-ai--ledgerguard.streamlit.app-0EA5E9?style=for-the-badge&logo=streamlit&logoColor=white)](https://ai-ledgerguard.streamlit.app/)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![LangGraph HITL](https://img.shields.io/badge/LangGraph-HITL%205--Node-6366F1?style=for-the-badge)](https://langchain-ai.github.io/langgraph/)
[![Gemini 3.8 + Groq Failover](https://img.shields.io/badge/LLM-Gemini%203.8%20%2B%20Groq%20Failover-F59E0B?style=for-the-badge)](src/llm_client.py)
[![Neon Postgres](https://img.shields.io/badge/Storage-Neon%20Postgres-10B981?style=for-the-badge&logo=postgresql&logoColor=white)](neon_schema.sql)
[![Google OIDC + Email Auth](https://img.shields.io/badge/Auth-Google%20OIDC%20%2B%20Email-38BDF8?style=for-the-badge)](src/auth.py)
[![LangSmith Eval](https://img.shields.io/badge/LangSmith%20Eval-100%25%20(12%2F12)-22C55E?style=for-the-badge)](https://aws.smith.langchain.com/o/352a12ca-9d8e-4900-b7c9-18bd64eba006/projects/p/c32d5719-f939-40db-a9d2-43befc1ad0b6)
[![Streamlit Cloud](https://img.shields.io/badge/Deployed-Streamlit%20Cloud-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://ai-ledgerguard.streamlit.app/)

> **Live Demo URL:** **[https://ai-ledgerguard.streamlit.app/](https://ai-ledgerguard.streamlit.app/)**
>
> **Autonomous Bank Statement Leak & Fee-Dispute Agent** combining deterministic Pandas accounting math, policy-grounded 768d FAISS RAG, cross-session **Neon Serverless Postgres** memory, multi-user **Google OIDC + Email/Password** auth, persistent LangGraph `interrupt()` approvals, automatic Gemini → Groq failover, and LangSmith observability.

---

## Try It Live in 30 Seconds

### Zero-Friction Guest Demo Mode
No sign-up required — open **[https://ai-ledgerguard.streamlit.app/](https://ai-ledgerguard.streamlit.app/)**:
1. Click **Launch Audit Studio →**, then **Load Month 1 Baseline** → **Run Statement Audit** *(saves 16 clean recurring baselines in Neon Postgres)*.
2. Click **Load Month 2 & Test Memory →** → **Run Statement Audit** *(pauses safely at LangGraph `interrupt()` with 4 caught leaks totaling `₹2,372.50`, including the silent `+25.25%` `CLOUDSTORAGE` hike `₹499 → ₹625`)*.
3. **Approve / Edit / Reject** items at the HITL gate → **Resume & Draft Approved Disputes** *(generates clause-cited `RBI-3.1` email drafts ready to copy or download as `.txt`)*.

### Private Cloud Vault (Optional)
Click the top-right **`Guest · N`** pill → **Sign In / Create Account** to unlock an isolated, persistent **Neon Cloud Postgres** recurring-bill vault and personal audit history using:
- **Google OAuth (`st.login`)** — native Streamlit OIDC sign-in.
- **Email & Password** — salted PBKDF2-SHA256 (`260,000` rounds) with constant-time verification.

---

## Problem & Solution

Most individuals lose money silently to duplicate payment-gateway retries, unnotified subscription price hikes, returning "zombie" charges, and waivable bank penalties (minimum balance fees, erroneous forex/DCC markups). Standard LLM chatbots hallucinate arithmetic, forget prior months, fabricate refund rules, and act without approval.

**LedgerGuard AI** solves all four failure modes:
1. **Deterministic Pandas Math:** 100% of CSV parsing, merchant normalization, 48-hour duplicate detection, and percentage-hike arithmetic runs in Pandas — zero LLM math.
2. **Cross-Session Long-Term Memory:** Persists normalized recurring baselines and audit history per user in **Neon Serverless Postgres** (with automatic local SQLite fallback) to catch silent `>10%` subscription hikes and dormant zombie charges.
3. **Policy-Grounded FAISS RAG:** Indexes 10 bank/RBI policy clauses across 3 Markdown schedules using `gemini-embedding-2-preview` (`768d`) so every eligibility verdict cites a verbatim clause and source document.
4. **Human-in-the-Loop (`interrupt()`):** Pauses via persistent `SqliteSaver` checkpoints before drafting any dispute email, requiring explicit **Approve / Edit / Reject** decisions.
5. **Production Resilience & Observability:** End-to-end LangSmith tracing (`LedgerGuard-AI-Prod`), automatic **Gemini → Groq** failover (`429`/`503`/`504`/`404`/timeout) with live UI alerts, strict `max_retries = 1` RAG rewrite cap, and a 12-case offline eval suite.

---

## Live Product Walkthrough

*All 6 screenshots captured directly from production at [https://ai-ledgerguard.streamlit.app/](https://ai-ledgerguard.streamlit.app/) (`1440×900`).*

### 1. Home — Executive Command Center
*Responsive top navbar (`Home`, `Audit Studio`, `Memory Vault`, `Policy KB`, `Telemetry`), live provider pill, Guest Demo badge, interactive constellation background, workspace KPIs, and 5-node pipeline overview.*
![Live Home Dashboard](docs/screenshots/01_home_dashboard.png)

### 2. Private Audit Vault — Google OIDC & Email Authentication
*Centered dark-glass `/auth` card displaying the active `Neon Cloud Postgres` pill, enabled `Continue with Google` OIDC button, `Sign In` / `Create Account` email tabs, and zero-friction Guest Demo continuation.*
![Live Auth Sign-In Vault](docs/screenshots/02_auth_vault_signin.png)

### 3. Audit Studio — Human-in-the-Loop Approval Gate (`interrupt()`)
*Month 2 audit paused safely at LangGraph `interrupt()` showing `19` parsed transactions, `4` flagged leaks (`₹2,372.50` total / `₹1,470.00` disputable), clause citations (`BFS-1.2`, `BFS-1.1`), verbatim quote expanders, and Approve/Edit controls.*
![Live Audit HITL Approval Gate](docs/screenshots/03_audit_hitl_gate.png)

### 4. Dispute Drafts — Clause-Cited `RBI-3.1` Email Generation
*After resuming with `Command(resume=decisions)`, Step 3 drafts formal dispute emails strictly for approved items (`2` drafts, `₹1,470.00` total disputed) with copyable Markdown bodies and `.txt` export.*
![Live Dispute Drafts](docs/screenshots/04_dispute_drafts.png)

### 5. Memory Vault — Neon Cloud Postgres Baselines & Audit History
*Unclipped Altair horizontal bar chart of top recurring merchants paired with the live **Recent Audit History** table capturing both `month_1_baseline.csv` (`gemini`) and `month_2_anomalies.csv` (`groq` failover).*
![Live Memory Vault and Audit History](docs/screenshots/05_memory_vault_history.png)

### 6. Telemetry & Evals — LangSmith Phase 5 Benchmarks
*Live session observability alongside the verified 12-case LangSmith offline eval dashboard (`100%` groundedness, `100%` accuracy, `0` false positives, `19,054` exact leaf tokens, and unclipped `st.pills` filters).*
![Live Telemetry and Evals Dashboard](docs/screenshots/06_telemetry_and_evals.png)

---

## Architecture & Tech Stack

### 5-Node LangGraph Orchestration

```mermaid
flowchart LR
    A["1. parse_and_detect<br/>(Deterministic Pandas)"] --> B["2. compare_long_term_memory<br/>(Read-Only Postgres / SQLite Recall)"]
    B --> C["3. rag_policy_audit<br/>(FAISS 768d RAG + Pydantic v2)"]
    C -- "low confidence &<br/>retry_count < 1" --> C
    C --> D["4. human_approval_gate<br/>(Pure interrupt + SqliteSaver)"]
    D -- "Command(resume=decisions)<br/>approve / edit" --> E["5. draft_and_persist<br/>(RBI-3.1 Drafts + Memory Update)"]
    D -- "all rejected" --> F((END))
    E --> F
```

### Complete Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Orchestration & HITL** | **LangGraph** 5-node graph + `SqliteSaver` (`interrupt()` / `Command(resume=...)`) |
| **LLM & Auto-Failover** | `gemini-3.8-flash` → Groq (`openai/gpt-oss-120b`, strict `json_schema`) with live UI warning + toast alerts |
| **Policy RAG** | **FAISS** + `gemini-embedding-2-preview` (`768d`, 10 clauses across 3 bank/RBI policy docs, `max_retries = 1`) |
| **Deterministic Math** | Pure **Pandas** parser (`src/parser.py`) + **Pydantic v2** structured outputs (`extra="forbid"`) |
| **Multi-User Auth (\$0)** | Native Streamlit **Google OIDC** (`streamlit[auth]`), salted **PBKDF2-SHA256** Email/Password (`src/auth.py`), and **Guest Demo** sandbox |
| **Isolated Cloud Storage (\$0)** | Dual-backend **Neon Serverless Postgres** (`psycopg[binary]`, auto-wake with zero 7-day pause, `users` / `recurring_baselines` / `audit_history`) + automatic **Local SQLite** fallback |
| **UI & Observability** | 5-page dark glassmorphic **Executive Fintech UI** (responsive top navbar, auto-closing account popover, dynamic `<canvas>` background) + **LangSmith** tracing & 12-case eval suite |

### Non-Negotiable Engineering Rules

1. **Deterministic Math Only:** Pandas handles all arithmetic, parsing, merchant normalization, and duplicate detection.
2. **Strict Pydantic v2 Contracts:** Every LLM call uses `.with_structured_output(Schema)`.
3. **Pure `human_approval_gate` Before `interrupt()`:** JSON-serializable payloads only; zero side effects prior to resume.
4. **Hard RAG Retry Cap:** Conditional query-rewrite loop is strictly bounded at `retry_count < 1`.
5. **Zero Committed Secrets:** Local `.env` and production `st.secrets` only; never logged or committed.

---

## Verified Phase 5 Evaluation Metrics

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
| **Actual Spend** | **\$0.00** | Free tiers (Gemini / Groq / Neon / Streamlit Cloud) |

- **LangSmith Experiment:** [View Run in LangSmith](https://aws.smith.langchain.com/o/352a12ca-9d8e-4900-b7c9-18bd64eba006/projects/p/c32d5719-f939-40db-a9d2-43befc1ad0b6)
- **Dataset Comparison:** [Compare `LedgerGuard-AI-Eval-12`](https://aws.smith.langchain.com/o/352a12ca-9d8e-4900-b7c9-18bd64eba006/datasets/e9989805-dbc1-4604-a448-5a747d211fea/compare?selectedSessions=c32d5719-f939-40db-a9d2-43befc1ad0b6)

---

## Project Structure

```text
LedgerGuard-AI/
├── app.py                        # Single Streamlit entrypoint & hidden multi-page router
├── requirements.txt              # Cross-platform deps (streamlit[auth], psycopg[binary], altair)
├── neon_schema.sql               # Neon Postgres reference DDL (auto-created on connect)
├── .streamlit/config.toml        # Dark Executive Fintech theme config
├── .env.example                  # Safe secrets & Google OIDC template
├── data/
│   ├── policies/                 # 3 Markdown policy docs (10 indexed clauses)
│   └── sample_statements/        # month_1_baseline.csv & month_2_anomalies.csv
├── docs/screenshots/             # 6 live production screenshots (1440x900)
├── src/
│   ├── config.py                 # Dual secret loader (.env + st.secrets) & OS-safe paths
│   ├── schemas.py                # Pydantic v2 models & AuditState TypedDict
│   ├── llm_client.py             # Gemini -> Groq automatic failover wrapper
│   ├── parser.py                 # Deterministic Pandas parser & leak detector
│   ├── memory.py                 # Dual Neon Postgres + SQLite baselines & audit history
│   ├── auth.py                   # Google OIDC, PBKDF2 email auth & Guest Demo isolation
│   ├── rag.py                    # Section-aware chunking & 768d FAISS cache
│   └── graph.py                  # 5-node LangGraph workflow + SqliteSaver HITL
├── ui/
│   ├── theme.py                  # Aurora CSS, interactive canvas, top navbar & popover
│   ├── home.py                   # Executive Command Center
│   ├── auth.py                   # Sign In / Create Account / Profile & History
│   ├── audit_studio.py           # 3-step HITL statement wizard
│   ├── memory_vault.py           # Recurring baselines, Altair chart & audit history
│   ├── policy_library.py         # Tabbed policy viewer & live FAISS RAG search
│   └── telemetry_evals.py        # Session telemetry & 12-case eval dashboard
└── evals/
    ├── test_cases.json           # 12 ground-truth policy/dispute scenarios
    ├── run_eval.py               # LangSmith SDK offline evaluator (SmithDB runs.query)
    └── eval_results.json         # Verified Phase 5 aggregate metrics artifact
```

---

## Local Setup

```powershell
# 1. Create Python 3.12 environment & install dependencies
uv venv --python 3.12 --seed .venv
.venv\Scripts\pip install -r requirements.txt

# 2. Configure local environment secrets
Copy-Item .env.example .env
# Fill in GOOGLE_API_KEY, GROQ_API_KEY, LANGSMITH_API_KEY, LANGSMITH_ENDPOINT, LANGSMITH_PROJECT
# Optional: set DATABASE_URL to connect Neon Postgres locally (falls back to ./.data/memory.db)

# 3. Launch the multi-page Executive Fintech UI
.venv\Scripts\streamlit run app.py
```

### Running CLI Checks & Offline Evals

```powershell
.venv\Scripts\python.exe -m src.parser
.venv\Scripts\python.exe -m evals.run_eval
```

---

## Streamlit Community Cloud Deployment

Deploys cleanly with zero config changes via `app.py`:
- **Live URL:** [https://ai-ledgerguard.streamlit.app/](https://ai-ledgerguard.streamlit.app/)
- **Schema Reference:** [`neon_schema.sql`](neon_schema.sql) *(auto-created on first connection via `CREATE TABLE IF NOT EXISTS`)*
- **Secrets (TOML — keep `DATABASE_URL` above `[auth]`):**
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
- **Fallback Storage:** When `DATABASE_URL` is omitted (e.g., local dev), persistence automatically routes to `./.data/memory.db` (Windows) or `/tmp/ledgerguard/memory.db` (Linux).
