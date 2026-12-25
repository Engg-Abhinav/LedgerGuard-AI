# LedgerGuard AI

**Autonomous Bank Statement Leak & Fee-Dispute Agent** built with **LangGraph, LangChain, FAISS Policy RAG, SQLite Long-Term Memory, LangSmith, Pydantic v2, and Streamlit**.

## Problem & Solution

Most individuals lose money silently to duplicate payment-gateway retries, unnotified subscription price hikes, returning "zombie" charges, and waivable bank penalties (minimum balance fees, erroneous forex/DCC markups). Standard LLM chatbots hallucinate arithmetic, forget prior months, fabricate refund rules, and act without approval.

**LedgerGuard AI** combines deterministic financial math with policy-grounded agentic orchestration:
1. **Deterministic Pandas Parsing:** 100% of CSV parsing, merchant normalization, 48-hour duplicate detection, and percentage-hike math runs in Pandas — zero LLM arithmetic.
2. **Cross-Session SQLite Long-Term Memory:** Tracks monthly normalized recurring baselines per user to catch silent `>10%` subscription hikes and dormant zombie charges.
3. **Policy-Grounded FAISS RAG:** Indexes bank fee schedules and RBI guidelines with `gemini-embedding-2-preview` (`768d`) so every eligibility verdict cites a verbatim policy clause and source document.
4. **Human-in-the-Loop (`interrupt()`):** Pauses cleanly via persistent `SqliteSaver` checkpoints before drafting any dispute email, requiring explicit **Approve / Edit / Reject** decisions.
5. **Resilience & Observability:** End-to-end LangSmith tracing, automatic **Gemini → Groq** failover (`429`/`503`/`504`/`404`/timeout), strict `max_retries=1` RAG rewrite cap, and a 12-case offline evaluation suite.

## 5-Node LangGraph Architecture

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

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **LLMs & Failover** | `langchain-google-genai` (`gemini-3.8-flash`) → `langchain-groq` (`openai/gpt-oss-120b`, strict `json_schema`) |
| **Embeddings & RAG** | `GoogleGenerativeAIEmbeddings` (`gemini-embedding-2-preview`, 768d) + FAISS local cache |
| **Orchestration & HITL** | `langgraph` + `langgraph-checkpoint-sqlite` (`SqliteSaver`) |
| **Long-Term Memory** | SQLite (`recurring_baselines`, OS-safe path: `/tmp/ledgerguard/` on Linux, `./.data/` locally) |
| **Deterministic Engine** | `pandas` + `pydantic` v2 (`extra="forbid"`) |
| **Observability & Evals** | `langsmith` (`LedgerGuard-AI` project, `LedgerGuard-AI-Eval-12` dataset) |
| **Frontend** | `streamlit` 3-step wizard |

## Non-Negotiable Engineering Rules

1. **Deterministic Math Only:** Pandas handles all arithmetic, parsing, merchant normalization, and duplicate detection.
2. **Strict Pydantic v2 Contracts:** Every LLM call uses `.with_structured_output(Schema)`.
3. **Pure `human_approval_gate` Before `interrupt()`:** JSON-serializable payloads only; zero side effects prior to resume.
4. **Hard RAG Retry Cap:** Conditional query-rewrite loop is strictly bounded at `retry_count < 1`.
5. **Zero Committed Secrets:** Local `.env` and production `st.secrets` only; never logged or committed.

## Phase 5 Verified Offline Evaluation Metrics

Measured via LangSmith SDK (`evals/run_eval.py`, experiment `ledgerguard-p5-60890f7f`, saved in [`evals/eval_results.json`](evals/eval_results.json)):

| Metric | Result | Target |
| :--- | :---: | :---: |
| **Citation Groundedness** | **100.0%** (12/12) | 100% grounded in FAISS & `data/policies/` |
| **Classification Accuracy** | **100.0%** (12/12) | Exact match on `disputable` / `non_disputable` / `needs_review` |
| **Non-Disputable False Positives** | **0** | 0 |
| **Max RAG Retry Count** | **1** | `<= 1` (`EVAL-01..11`: `0`, ambiguous `EVAL-12`: `1`) |
| **p50 / p95 Latency** | **7,474.6 ms / 19,158.6 ms** | Bounded single-pass + 1 retry |
| **Active Provider / Failover** | **Groq** (`failover_triggered=True`) | Seamless fallback on Gemini `503` spike |
| **Token Usage (12 cases)** | **19,054** (11,908 prompt / 7,146 comp) | Leaf LLM spans via SmithDB `runs.query` (no rollup double-count) |

- **LangSmith Experiment:** [View Run in LangSmith](https://aws.smith.langchain.com/o/352a12ca-9d8e-4900-b7c9-18bd64eba006/projects/p/c32d5719-f939-40db-a9d2-43befc1ad0b6)
- **Dataset Comparison:** [Compare `LedgerGuard-AI-Eval-12`](https://aws.smith.langchain.com/o/352a12ca-9d8e-4900-b7c9-18bd64eba006/datasets/e9989805-dbc1-4604-a448-5a747d211fea/compare?selectedSessions=c32d5719-f939-40db-a9d2-43befc1ad0b6)

## Local Setup

```powershell
# 1. Create Python 3.12 environment & install dependencies
uv venv --python 3.12 --seed .venv
.venv\Scripts\pip install -r requirements.txt

# 2. Configure local environment secrets
Copy-Item .env.example .env
# Fill in GOOGLE_API_KEY, GROQ_API_KEY, LANGSMITH_API_KEY, LANGSMITH_ENDPOINT, LANGSMITH_PROJECT

# 3. Run the 3-step Streamlit wizard
.venv\Scripts\streamlit run app.py
```

### Quick 30-Second Demo Flow
1. Click **Load Month 1 Baseline** → **Run Statement Audit** (saves 16 clean recurring baselines).
2. Click **Load Month 2 Anomaly Statement** → **Run Statement Audit** (pauses at `interrupt()` with 4 flagged anomalies including the `+25.25%` `CLOUDSTORAGE` price hike).
3. Approve/edit items → **Resume & Draft Approved Disputes** → download formal clause-cited `.txt` dispute emails.
4. Click **Reset Demo Memory** in the sidebar to replay anytime.

### Running Evaluations

```powershell
.venv\Scripts\python.exe -m src.parser
.venv\Scripts\python.exe -m evals.run_eval
```

## Streamlit Community Cloud Deployment

1. Push this repository to GitHub (`main` branch).
2. Visit [share.streamlit.io](https://share.streamlit.io) → **Create app** → select repo `Engg-Abhinav/LedgerGuard-AI`, branch `main`, main file `app.py`.
3. Under **Advanced settings → Secrets**, paste:
   ```toml
   GOOGLE_API_KEY = "your_gemini_api_key"
   GROQ_API_KEY = "your_groq_api_key"
   LANGSMITH_TRACING = "true"
   LANGSMITH_API_KEY = "your_langsmith_api_key"
   LANGSMITH_ENDPOINT = "https://aws.api.smith.langchain.com"
   LANGSMITH_PROJECT = "LedgerGuard-AI-Prod"
   ```
   *(Match `LANGSMITH_ENDPOINT` to your LangSmith workspace region: `aws`, `api`, `eu.api`, or `apac.api`.)*
4. Click **Deploy**, then smoke-test Month 1 → Month 2 → Approve/Resume on the live `.streamlit.app` URL.
