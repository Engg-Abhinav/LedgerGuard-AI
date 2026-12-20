# LedgerGuard AI — System Blueprint

## 1. Problem Statement
Most individuals rarely audit their monthly bank or credit card statements line by line. As a result, they routinely lose money to:
*   **Silent Subscription Hikes & Zombie Charges:** Recurring SaaS, gym, or utility bills that quietly increase by 10–30% or reappear after cancellation.
*   **Duplicate Charges:** Accidental double swipes or UPI/gateway retries that go unnoticed in cluttered transaction logs.
*   **Disputable Bank Fees:** Minimum balance penalties, unexpected forex/DCC markups, late fees, and maintenance charges that banks will often waive—if the customer knows the exact policy clause and files a dispute within the allowed window.

Standard LLM chatbots fail at this problem because they hallucinate arithmetic, forget prior months' spending baselines, fabricate bank refund rules, and lack a safe approval boundary before taking action.

---

## 2. Proposed Solution
**LedgerGuard AI** is a stateful, production-instrumented **Bank Statement Leak & Fee-Dispute Agent** built with **LangChain, LangGraph, RAG, Long-Term Memory, and LangSmith**.

It solves the problem through a hybrid deterministic + agentic architecture:
1.  **Deterministic Financial Math:** Pandas handles 100% of CSV parsing, merchant normalization, duplicate detection, and percentage-hike math—zero LLM arithmetic.
2.  **Cross-Session Long-Term Memory:** SQLite persists each user's normalized recurring-bill baseline across months to automatically catch subtle subscription price hikes and returning zombie charges.
3.  **Policy-Grounded RAG:** A FAISS vector store indexes bank fee schedules and chargeback/dispute policies so every refund eligibility verdict cites an exact policy clause and source document.
4.  **Human-in-the-Loop (`interrupt()`):** LangGraph pauses execution via `SqliteSaver` checkpoints before drafting any dispute email, requiring explicit user approval (`Approve`, `Edit`, or `Reject`).
5.  **Production Observability & Resilience:** End-to-end LangSmith tracing, a 12-case offline evaluation suite, bounded retry loops (`max_retries = 1`), and automatic Gemini-to-Groq LLM failover.

---

## 3. Tech Stack & Architecture

| Layer | Technology | Role in LedgerGuard AI |
| :--- | :--- | :--- |
| **LLM & Failover** | `langchain-google-genai` (`gemini-3.8-flash`) + `langchain-groq` (`openai/gpt-oss-120b`) | Primary reasoning & structured extraction with automatic failover on HTTP `429`/`503` rate limits or `404` model errors |
| **RAG Pipeline** | `langchain`, `langchain-text-splitters`, `GoogleGenerativeAIEmbeddings` (`gemini-embedding-2-preview`), FAISS | Indexes bank fee schedules and chargeback/dispute policies with section metadata for clause-cited verdicts |
| **Orchestration & HITL** | `langgraph` + `langgraph-checkpoint-sqlite` (`SqliteSaver`) | 5-node stateful graph with retry guardrails and native `interrupt()` / `Command(resume=...)` human approval |
| **Long-Term Memory** | SQLite (`memory.db`) | Persists monthly recurring-bill baselines across sessions to flag silent subscription hikes and zombie charges |
| **Deterministic Engine** | Pandas + Pydantic v2 | Parses CSVs, normalizes messy UPI/card merchant strings, and runs deterministic math for duplicates, totals, and % spikes |
| **Observability & Evals** | `langsmith` | End-to-end trace trees, token/latency tracking, loop-count monitoring, and a 12-case offline evaluation suite |
| **Frontend & Hosting** | Streamlit (3-step wizard) on Streamlit Community Cloud | Interactive upload, live audit stream, approval controls, and failover telemetry |

---

## 4. Non-Negotiable Engineering Rules
1.  **Deterministic Math Only:** Never ask the LLM to sum balances, calculate percentage hikes, or detect exact duplicate amounts. Pandas handles all arithmetic; the LLM handles policy interpretation and drafting.
2.  **Strict Pydantic v2 Contracts:** Every LLM call must use `.with_structured_output(Schema)` so downstream graph nodes never parse raw unstructured strings.
3.  **Isolated HITL Interrupts:** When LangGraph resumes from `interrupt()`, it re-executes the interrupted node from its first line. Keep the approval node dedicated strictly to pausing and routing, with zero side effects before the approval check.
4.  **Hard Loop Cap:** The RAG query-rewrite conditional edge is strictly bounded (`max_retries = 1`) to guarantee zero infinite loops.
5.  **Zero Committed Secrets:** All API keys stay in a git-ignored `.env` locally and Streamlit Secrets in production.

---

## 5. Project Folder Structure (`D:\LedgerGuard-AI`)

```text
D:\LedgerGuard-AI\
├── BLUEPRINT.md                  # Master architecture & state contracts
├── ROADMAP.md                    # Setup, 6-phase build plan & deployment guide
├── AI_LOG.md                     # Incremental session flight log
├── .env                          # Local API keys (git-ignored)
├── .env.example                  # Safe template committed to GitHub
├── .gitignore                    # Ignores .env, __pycache__, *.db, .venv
├── requirements.txt              # Pinned dependencies for Streamlit Cloud
├── app.py                        # 3-step Streamlit UI + HITL resume controls
├── data/
│   ├── policies/                 # RAG knowledge base (Markdown)
│   │   ├── bank_fee_schedule.md
│   │   ├── forex_and_card_fees.md
│   │   └── chargeback_and_rbi_rules.md
│   └── sample_statements/        # Synthetic CSVs for 1-click live demo
│       ├── month_1_baseline.csv
│       └── month_2_anomalies.csv
├── src/
│   ├── __init__.py
│   ├── config.py                 # Dual secret loader (.env + st.secrets) & cloud-safe paths
│   ├── schemas.py                # Pydantic v2 models + LangGraph TypedDict state
│   ├── llm_client.py             # Gemini -> Groq automatic failover wrapper
│   ├── parser.py                 # Deterministic Pandas parser & leak detector
│   ├── memory.py                 # SQLite long-term recurring-bill store
│   ├── rag.py                    # Chunking, embeddings & FAISS policy retriever
│   └── graph.py                  # 5-node LangGraph workflow + SqliteSaver HITL
└── evals/
    ├── test_cases.json           # 12 ground-truth policy/dispute test cases
    └── run_eval.py               # Automated LangSmith offline evaluator
```

---

## 6. Core State & 5-Node LangGraph Design

### Shared Graph State (`src/schemas.py`)
Define strict Pydantic v2 models (`Transaction`, `FlaggedItem`, `PolicyVerdict`, `DisputeDraft`) carried inside a typed `AuditState`:
*   `user_id`: Identifies whose long-term recurring baseline to load from SQLite.
*   `raw_transactions`: Normalized list of parsed statement rows.
*   `flagged_items`: Anomalies detected by Pandas + Long-Term Memory (duplicates, bank fees, price hikes, zombie charges).
*   `policy_verdicts`: RAG-verified eligibility status (`disputable`, `non_disputable`, `needs_review`), exact policy quote, and document source.
*   `retry_count`: Integer counter capped at `1` for low-confidence RAG rewrites.
*   `human_decisions`: Approval map returned via `Command(resume=...)` (`approve`, `edit`, or `reject` per item).
*   `dispute_drafts`: Final formal dispute emails generated strictly for approved items.
*   `telemetry`: Tracks active provider (`gemini` vs. `groq`), failover events, and node latencies.

### Node-by-Node Execution Flow
```text
[1. parse_and_detect]
        │
        ▼
[2. compare_long_term_memory]
        │
        ▼
[3. rag_policy_audit] ──(low confidence & retry_count < 1)──┐
        │ ▲                                                 │
        │ └──────────────(rewrite query once)───────────────┘
        ▼
[4. human_approval_gate]  <── LangGraph interrupt() + SqliteSaver
        │
        ▼ (Command(resume=decisions))
[5. draft_and_persist]    ──> Drafts approved emails + updates SQLite memory
```

1.  **`parse_and_detect` (Deterministic):** Reads the uploaded CSV with Pandas, cleans messy prefixes (e.g., `UPI/RAZORPAY*NETFLIX` -> `NETFLIX`), and flags exact duplicate charges (same merchant + same amount within 48 hours) and explicit bank fee line items (forex markup, minimum balance penalty, late fee, SMS/maintenance charges).
2.  **`compare_long_term_memory` (Stateful Recall):** Loads the user's prior monthly merchant baseline from SQLite. Flags any recurring subscription whose price jumped by more than 10% month-over-month or any dormant/zombie charge that reappeared.
3.  **`rag_policy_audit` (LangChain + RAG + Guardrail Loop):** Queries the FAISS policy retriever for each flagged fee to check refund/waiver rules and dispute time windows. A conditional edge evaluates retrieval confidence: if chunks miss the fee type and `retry_count < 1`, it rewrites the query once and loops back; otherwise it proceeds forward.
4.  **`human_approval_gate` (LangGraph `interrupt()`):** Pauses graph execution and persists the checkpoint via `SqliteSaver`. Surfaces a clean JSON-serializable payload of all disputable items (amount, reason, cited policy clause) to Streamlit. Execution stays paused until the user clicks **Approve**, **Edit**, or **Reject**, sending `Command(resume=decisions)` with the same `thread_id`.
5.  **`draft_and_persist` (Action + Memory Update):** Generates concise, clause-cited bank dispute emails strictly for approved items, saves the current month's normalized recurring charges back into SQLite long-term memory, and closes the LangSmith trace.