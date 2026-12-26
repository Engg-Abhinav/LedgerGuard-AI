# LedgerGuard AI — Session Flight Log (`AI_LOG.md`)

> Always read the **last logged entry** at the start of a new task, and append a new plain-English entry after running verification checks at the end of every task.

## Build Phase Checklist

- [x] **Phase 0:** Workspace Bootstrap, AI Context Setup & Environment Verification
- [x] **Phase 1:** Synthetic Data & Policy Knowledge Base (`data/policies/*.md`, `data/sample_statements/*.csv`)
- [x] **Phase 2:** Contracts, LLM Failover & Deterministic Parser (`src/config.py`, `src/schemas.py`, `src/llm_client.py`, `src/parser.py`)
- [x] **Phase 3:** RAG Policy Retriever & SQLite Long-Term Memory (`src/rag.py`, `src/memory.py`)
- [x] **Phase 4:** LangGraph Orchestrator + HITL `interrupt()` (`src/graph.py`)
- [x] **Phase 5:** LangSmith Observability & Offline Eval Suite (`evals/test_cases.json`, `evals/run_eval.py`)
- [x] **Phase 6:** 3-Step Streamlit Wizard & Deployment (`app.py`, `requirements.txt`, Streamlit Community Cloud)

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

---

## [Step 01 — Synthetic Data & Policy Knowledge Base]

- **Date:** 2026-12-21
- **Status:** PASS — Ready for Phase 2

### What Was Done
I created the 3 Markdown bank/RBI policy documents for Phase 3 RAG indexing and the 2 synthetic Indian bank statement CSVs for deterministic parsing and cross-month memory testing:

- **Created `data/policies/bank_fee_schedule.md` (39 lines, 5 clauses):** `BFS-1.1` (AMB/MAB ₹590 one-time waiver within 30 days), `BFS-1.2` (duplicate charges within 48h, 60-day dispute window), `BFS-1.3` (SMS alert/maintenance fees), `BFS-1.4` (annual fees, 90-day window), and `BFS-1.5` (late payment fee, 3-day grace period waiver).
- **Created `data/policies/forex_and_card_fees.md` (26 lines, 2 clauses):** `FX-2.1` (erroneous forex markup & unconsented DCC, 45-day window) and `FX-2.2` (e-mandate 24h pre-debit notice, >10% silent price hikes & zombie charges, 45-day window, T+1 post-revocation NACH reversal).
- **Created `data/policies/chargeback_and_rbi_rules.md` (32 lines, 3 clauses):** `RBI-3.1` (6 mandatory dispute filing fields), `RBI-3.2` (RBI Circular `DPSS.CO.PD No.629/02.01.014/2019-20` T+1 / T+5 auto-reversal TAT + ₹100/day delay compensation), and `RBI-3.3` (unauthorised transaction liability — 3 working days / 5 calendar days effective Jan 1, 2027, 10-working-day shadow credit, Principal Nodal Officer & RBI Ombudsman `cms.rbi.org.in` escalation after 30 days).
- **Created `data/sample_statements/month_1_baseline.csv` (17 rows, October 2026):** Clean baseline with salary credit, rent, utilities, groceries/dining, and recurring subscriptions (`CLOUDSTORAGE` ₹499.00, `MUSICSTREAM` ₹119.00, `FITLIFE GYM` ₹1500.00, `NETFLIX` ₹649.00) using realistic Indian banking prefixes (`NEFT/`, `ACH/`, `UPI/RAZORPAY*`, `UPI/PAYU*`, `POS/`). Zero fee rows and zero duplicate pairs.
- **Created `data/sample_statements/month_2_anomalies.csv` (19 rows, November 2026):** Normal salary, bills, and unchanged subscriptions plus exactly 4 planted test anomalies:
  1. Duplicate within 24h: `UPI/ZOMATO*ORDER` ₹845.00 (`TXN2026110801` on `2026-11-08` and `TXN2026110901` on `2026-11-09`).
  2. Minimum Balance Penalty: `BANK FEE - MINIMUM BALANCE PENALTY INCL GST` ₹590.00 (`TXN2026111401`).
  3. Forex Markup Fee: `CARD FOREX MARKUP FEE 3.5% - DCC INTL` ₹312.50 (`TXN2026111801`).
  4. Silent >10% Subscription Hike: `UPI/RAZORPAY*CLOUDSTORAGE` ₹499.00 -> ₹625.00 (+25.25%, `TXN2026110501`).

### Verification Commands & Results
Ran a Python validation script inside `.venv\Scripts\python.exe -` verifying policy headers/clauses, Pandas schema & integrity checks, baseline cleanliness, planted anomaly detection, and printing full CSV previews:

- **Policy Markdown check — PASS** (exit code 0)
  - `bank_fee_schedule.md`: 39 lines | 5 sections | clauses=`['BFS-1.1', 'BFS-1.2', 'BFS-1.3', 'BFS-1.4', 'BFS-1.5']`
  - `forex_and_card_fees.md`: 26 lines | 2 sections | clauses=`['FX-2.1', 'FX-2.2']`
  - `chargeback_and_rbi_rules.md`: 32 lines | 3 sections | clauses=`['RBI-3.1', 'RBI-3.2', 'RBI-3.3']`
- **CSV schema & integrity check — PASS**
  - `month_1_baseline.csv`: `rows=17 | cols=['transaction_id', 'date', 'description', 'amount', 'type'] | nulls=0 | unique_ids=True | dates=2026-10-01..2026-10-29 | all_positive=True | types=['CREDIT', 'DEBIT']`
  - `month_2_anomalies.csv`: `rows=19 | cols=['transaction_id', 'date', 'description', 'amount', 'type'] | nulls=0 | unique_ids=True | dates=2026-11-01..2026-11-28 | all_positive=True | types=['CREDIT', 'DEBIT']`
- **Month 1 baseline cleanliness — PASS**
  - Fee-keyword rows: `0` (expected `0`)
  - Duplicate `(description, amount)` rows: `0` (expected `0`)
- **Month 2 planted anomalies — PASS**
  - `[1]` Duplicate within 24h: `TXN2026110801` (`2026-11-08`) & `TXN2026110901` (`2026-11-09`), `UPI/ZOMATO*ORDER`, `845.0`
  - `[2]` Bank Fee: `TXN2026111401` | `2026-11-14` | `BANK FEE - MINIMUM BALANCE PENALTY INCL GST` | `INR 590.00`
  - `[3]` Bank Fee: `TXN2026111801` | `2026-11-18` | `CARD FOREX MARKUP FEE 3.5% - DCC INTL` | `INR 312.50`
  - `[4]` Subscription Hike (`UPI/RAZORPAY*CLOUDSTORAGE`): `INR 499.00 -> INR 625.00 (+25.25%)`
  - Other common merchants with >10% hike: `[]` (no accidental false positives).

### Issues, Deviations & Decisions
- **Policy document conciseness:** `forex_and_card_fees.md` (26 lines) and `chargeback_and_rbi_rules.md` (32 lines) are slightly tighter than the rough ~40–70 line target, which keeps each `##` clause compact and intact for Phase 3's `chunk_size=500, overlap=80` splitter without filler text.
- **Substring safety in CSV descriptions:** Avoided normal merchant words that could falsely trigger fee-keyword substring matches (such as `COFFEE`, which contains `FEE`) and kept all non-anomaly month-over-month price changes strictly under +10%.

### Exact Next Step
Start **Phase 2 — Contracts, LLM Failover & Deterministic Parser**: implement `src/config.py`, `src/schemas.py`, `src/llm_client.py`, and `src/parser.py`, then run `python -m src.parser` against `data/sample_statements/month_2_anomalies.csv` to verify 100% deterministic detection of duplicates and bank fees before invoking any LLM.

---

## [Step 02 — Contracts, LLM Failover & Deterministic Parser]

- **Date:** 2026-12-21
- **Status:** PASS — Ready for Phase 3

### What Was Done
I built the 4 core Phase 2 modules in `src/`, cleaned up the Gemini sampling warning, and verified both deterministic parsing and live primary/failover LLM connectivity:

- **`src/config.py` (46 total lines / 36 non-blank):** Dual secret loader (`load_secrets()` via `python-dotenv` + safe `streamlit.secrets` fallback), OS-safe paths (`STORAGE_DIR`, `MEMORY_DB_PATH`, `CHECKPOINTS_DB_PATH`, `FAISS_INDEX_DIR`), and model constants (`PRIMARY_MODEL="gemini-3.8-flash"`, `FALLBACK_MODEL="openai/gpt-oss-120b"`, `EMBEDDING_MODEL="gemini-embedding-2-preview"`).
- **`src/schemas.py` (80 total lines / 59 non-blank):** Strict Pydantic v2 contracts (`Transaction`, `FlaggedItem`, `PolicyVerdict`, `DisputeDraft` with `extra="forbid"`) and JSON-serializable `AuditState(TypedDict, total=False)`.
- **`src/llm_client.py` (102 total lines / 83 non-blank):** `get_structured_llm(schema, telemetry)` wrapping `ChatGoogleGenerativeAI(model=PRIMARY_MODEL)` (without `temperature=0` to avoid fixed-default warning) and `ChatGroq(model=FALLBACK_MODEL, temperature=0)` fallback with automatic failover on `429`/`503`/`404`/`RESOURCE_EXHAUSTED`/`quota`/`rate_limit`, `[ALERT][LLM FAILOVER]` warning + print, and structured telemetry updates.
- **`src/parser.py` (168 total lines / 143 non-blank):** Pure deterministic Pandas parser (`normalize_merchant`, `parse_and_detect_statement`, CLI `__main__`) detecting 48-hour duplicate `DEBIT` charges and bank fee keywords.

### Verification Commands & Results
1. **Deterministic parser on `month_2_anomalies.csv` (`.venv\Scripts\python.exe -m src.parser`) — PASS**
   - Flagged **exactly 3 items**, subtotal **INR 1,747.50**:
     - `FLAG-001 | TXN2026110901 | 2026-11-09 | duplicate_charge | INR 845.00`
     - `FLAG-002 | TXN2026111401 | 2026-11-14 | bank_fee | INR 590.00`
     - `FLAG-003 | TXN2026111801 | 2026-11-18 | bank_fee | INR 312.50`
2. **Deterministic parser on `month_1_baseline.csv` — PASS**
   - Flagged **0 items** (`INR 0.00`, zero false positives).
3. **`.env` key format check (no values printed) — PASS**
   - `GOOGLE_API_KEY: present=True, len=53, looks_placeholder=False, has_whitespace=False`
   - `GROQ_API_KEY: present=True, len=56, looks_placeholder=False, has_whitespace=False`
   - `LANGSMITH_API_KEY: present=True, len=51, looks_placeholder=False, has_whitespace=False`
4. **Live Check 3A (Simulated `429 RESOURCE_EXHAUSTED` -> Live Groq `openai/gpt-oss-120b`) — PASS**
   - Printed `[ALERT][LLM FAILOVER] Gemini (gemini-3.8-flash) unavailable/quota hit (429 RESOURCE_EXHAUSTED: simulated Gemini quota exhaustion). Automatically switched to Groq (openai/gpt-oss-120b).`
   - Returned `SmokeReply(ok=True, summary='Groq failover verified')`
   - `telemetry["active_provider"] == "groq"`, `failover_triggered == True`, `failover_notice` populated, 1 `failover_events` entry.
5. **Live Check 3B (Unmocked Live Gemini `gemini-3.8-flash`) — PASS**
   - Returned `SmokeReply(ok=True, summary='Live primary connectivity verified')`
   - `telemetry["active_provider"] == "gemini"`, `failover_triggered == False`
   - `Temperature warnings caught: 0`

### Issues, Deviations & Decisions
- **Gemini `temperature` cleanup:** Removed `temperature=0` from `ChatGoogleGenerativeAI(model=PRIMARY_MODEL)` (kept on `ChatGroq(model=FALLBACK_MODEL, temperature=0)`), eliminating the `UserWarning` cleanly.
- **Line count note:** Current `src/*.py` totals 396 total lines (321 non-blank) including docstrings, strict validation, and CLI reporting; Phases 3–4 will stay tight and concise.
- **LangSmith `403 Forbidden` heads-up (for Phase 5):** During live LLM checks, LangSmith's background ingest thread logged `403 Client Error: Forbidden` for `https://api.smith.langchain.com/runs/multipart`. LLM execution itself was completely unaffected (exit code 0), but check `LANGSMITH_ENDPOINT` (e.g., US vs. EU region) and `LANGSMITH_API_KEY` permissions before Phase 5 tracing/evals.

### Exact Next Step
Start **Phase 3 — RAG Policy Retriever & SQLite Long-Term Memory**: implement `src/rag.py` (chunk `data/policies/*.md` with `chunk_size=500, overlap=80`, embed with `gemini-embedding-2-preview` at 768 dims, cache local FAISS index, expose `retrieve_policy_clauses(query, k=3)`) and `src/memory.py` (`recurring_baselines` SQLite table, `detect_memory_anomalies`, `update_baselines`), then verify Month 1 -> Month 2 catches the ₹499 -> ₹625 Cloud Storage hike.

---

## [Step 03 — RAG Policy Retriever & SQLite Long-Term Memory]

- **Date:** 2026-12-21
- **Status:** PASS — Ready for Phase 4

### What Was Done
I implemented both Phase 3 modules in `src/` with zero LLM calls in memory detection and live Gemini Embedding 2 indexing for policy RAG:

- **`src/rag.py` (138 total lines / 118 non-blank):**
  - Splits `data/policies/*.md` by `## ` section headings first so every chunk preserves exact `source`, `section`, and `clause_id` metadata, then applies `RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=80)` and keeps the owning section header inside every chunk.
  - Embeds with `GoogleGenerativeAIEmbeddings(model="gemini-embedding-2-preview", output_dimensionality=768)` and caches the FAISS index + SHA-256 `manifest.json` in `FAISS_INDEX_DIR` (`.data/faiss_index/`).
  - Supports both in-process (`memory_cache`) and cross-process (`disk_cache`, `allow_dangerous_deserialization=True`) cache hits without rebuilding.
  - Exposes `build_or_load_vectorstore()`, `retrieve_policy_hits(query, k=3)` (structured dicts with `score`), and `retrieve_policy_clauses(query, k=3)` (prompt-ready formatted clauses).
- **`src/memory.py` (180 total lines / 160 non-blank):**
  - Initializes SQLite table `recurring_baselines(user_id, merchant, avg_amount, last_seen_date, occurrence_count)` in `MEMORY_DB_PATH` (`.data/memory.db`) with optional `db_path` override.
  - Implements strictly read-only `detect_memory_anomalies()` flagging `price_hike` (`> 10.0%` vs. prior average) and `zombie_charge` (`>= 60` day gap).
  - Implements `update_baselines()` (excludes fee-keyword rows so one-off penalties don't pollute baselines, updates running average), `get_baselines()`, and `reset_user_memory()`.

### Verification Commands & Results
1. **SQLite Long-Term Memory Check (`.venv\Scripts\python.exe -`) — PASS**
   - `Month 1 upserted=16, stored_rows=16`
   - `Month 2 memory anomalies: 1`
     - `MEM-001 | TXN2026110501 | CLOUDSTORAGE | price_hike | prior=499.0 -> 625.0 (+25.25%)` (0 false positives on all other rows)
   - `Read-only check: PASS` (DB unchanged after `detect_memory_anomalies`)
   - `Synthetic zombie test: 1 flag(s)` — `MEM-001 | TXN2026122401 | NETFLIX | zombie_charge` (75-day gap)
   - `Reset cleanup: deleted=16, remaining=0`
2. **Live FAISS RAG Build & Retrieval Check (`gemini-embedding-2-preview`, 768d) — PASS**
   - `Load mode: rebuilt | Index dir: .data\faiss_index | Index dim: 768 | vectors: 21`
   - Query 1 (`'minimum balance penalty waiver 590'`): top hits `BFS-1.1` (`0.4519`), `BFS-1.1` (`0.5059`), `BFS-1.5` (`0.672`)
   - Query 2 (`'card forex markup fee 3.5% DCC'`): top hits `FX-2.1` (`0.441`), `FX-2.1` (`0.4495`), `FX-2.1` (`0.4647`)
   - Query 3 (`'duplicate charge same merchant 24 hours auto reversal'`): top hits `BFS-1.2` (`0.3327`), `RBI-3.2` (`0.4677`), `RBI-3.2` (`0.4792`)
   - In-process cache reuse verified (`load_mode=memory_cache`).
3. **Fresh-Process Disk Cache Reload Check — PASS**
   - `Fresh process load_mode: disk_cache | Top hit: bank_fee_schedule.md | BFS-1.1 | score=0.4519`
4. **Line Counts & Git Ignore Check — PASS**
   - `src/*.py`: `config.py` (46), `llm_client.py` (102), `memory.py` (180), `parser.py` (168), `rag.py` (138), `schemas.py` (80), `__init__.py` (0) — **TOTAL: 714 total lines (599 non-blank)**.
   - `.gitignore` verified ignoring `.env`, `.data/`, `.data/memory.db`, and `.data/faiss_index/`.

### Issues, Deviations & Decisions
- **Clean line-count note:** `src/rag.py` (138 total / 118 non-blank) and `src/memory.py` (180 total / 160 non-blank) are clean and readable with docstrings, type annotations, and SHA-256 manifest caching so stale FAISS indexes are automatically rebuilt if policy Markdown changes. Total `src/` is 599 non-blank lines (714 total).
- **No Phase 4 files created yet:** `src/graph.py` is strictly deferred to Phase 4.

### Exact Next Step
Start **Phase 4 — LangGraph Orchestrator + HITL `interrupt()`**: build `src/graph.py` wiring the 5-node workflow (`parse_and_detect -> compare_long_term_memory -> rag_policy_audit -> human_approval_gate -> draft_and_persist`) with `max_retries=1` RAG rewrite loop, `SqliteSaver` checkpoints, pure `human_approval_gate` before `interrupt()`, and verify the 2-step pause + `Command(resume=...)` CLI test.

---

## [Step 04 — LangGraph Orchestrator + HITL `interrupt()`]

- **Date:** 2026-12-25
- **Status:** PASS — Ready for Phase 5

### What Was Done
I implemented the 5-node LangGraph orchestrator in `src/graph.py` and hardened `src/llm_client.py` after catching real-world Gemini timeout and Groq schema/TPM edge cases during live end-to-end testing:

- **`src/graph.py` (284 total lines / 244 non-blank):**
  - Exact 5-node topology: `parse_and_detect -> compare_long_term_memory -> rag_policy_audit -> human_approval_gate -> draft_and_persist`.
  - `parse_and_detect`: deterministic Pandas parsing, JSON-serializable state, initializes `telemetry` (`summary_stats`, `node_latencies_ms`, `retrieved_clauses_by_item`, failover metadata).
  - `compare_long_term_memory`: read-only SQLite recall appending deduplicated `price_hike` / `zombie_charge` flags.
  - `rag_policy_audit`: single `retrieve_policy_hits()` call per audited item (logged in `telemetry["retrieved_clauses_by_item"]`), strict `PolicyVerdict` evaluation, and a hard-capped `max_retries=1` rewrite loop re-auditing only `low`-confidence or `needs_review` items.
  - `human_approval_gate`: 100% pure before `interrupt(payload)` (zero side effects, JSON-serializable payload); skips pause cleanly when `flagged_items` is empty; routes to `END` if all flagged items are rejected.
  - `draft_and_persist`: drafts `RBI-3.1` dispute emails strictly for `approve`/`edit` items with deterministic `disputed_amount`, then calls `update_baselines()` in SQLite.
  - Exposes `get_sqlite_checkpointer(db_path)` context manager and `build_graph(checkpointer, checkpoint_db_path)` using `SqliteSaver` (`check_same_thread=False`).
- **`src/llm_client.py` (111 total lines / 92 non-blank, hardened during live test):**
  - Added fail-fast timeouts (`max_retries=0, timeout=15` on Gemini; `max_retries=3, timeout=30` on Groq).
  - Added `504`, `DEADLINE_EXCEEDED`, and `timeout` markers to `FAILOVER_MARKERS` plus sticky Groq routing within the same audit session once failover triggers.
  - Switched Groq `.with_structured_output()` to `method="json_schema"` for strict schema compliance.

### Verification Commands & Results
Ran the 4-scenario live end-to-end HITL suite in `.venv\Scripts\python.exe -u -` (exit code `0`, `117.3s` total):

1. **Scenario 1 — Month 1 Clean Baseline (No False Interrupt) — PASS**
   - `Interrupted: False | Flagged: 0 | Drafts: 0 | Baselines saved: 16` (`0.9s`)
   - `Telemetry latencies: {'parse_and_detect': 27.9, 'compare_long_term_memory': 1.0, 'rag_policy_audit': 0.0, 'draft_and_persist': 198.7}`
2. **Scenario 2 — Month 2 Anomalies Pause at `__interrupt__` — PASS**
   - Gemini hit real `504 DEADLINE_EXCEEDED`; automatic failover emitted `[ALERT][LLM FAILOVER]` and switched seamlessly to Groq (`openai/gpt-oss-120b`).
   - `Interrupted: True | Payload JSON bytes: 4167 | Flagged items: 4 | Drafts while paused: 0`
   - `Summary: {'flagged_count': 4, 'total_flagged_amount': 2372.5, 'debit_total': 41179.5}`
   - `Retry count: 1` (live-verified bounded retry loop triggered on `FLAG-003` and stopped cleanly at `1`.)
   - Verdicts:
     - `FLAG-001 | TXN2026110901 | duplicate_charge | INR 845.00 | disputable | BFS-1.2 (bank_fee_schedule.md) | conf=high`
     - `FLAG-002 | TXN2026111401 | bank_fee | INR 590.00 | disputable | BFS-1.1 (bank_fee_schedule.md) | conf=high`
     - `FLAG-003 | TXN2026111801 | bank_fee | INR 312.50 | needs_review | FX-2.1 (forex_and_card_fees.md) | conf=low`
     - `MEM-001 | TXN2026110501 | price_hike | INR 625.00 | disputable | FX-2.2 (forex_and_card_fees.md) | conf=high`
   - `Retrieved clause logs recorded for items: ['FLAG-001', 'FLAG-002', 'FLAG-003', 'MEM-001']`
3. **Scenario 3 — Cross-Restart Resume via `SqliteSaver` — PASS**
   - Re-instantiated a fresh graph + `SqliteSaver`, resumed `thread_id="p4-m2"` (`1 approve`, `1 edit` with note, `2 reject`).
   - `Drafts generated: 2` (`TXN2026110901` INR `845.00` and `TXN2026111401` INR `590.00`), both passed `RBI-3.1(txn=True, amt=True, clause=True)`.
   - `Baselines updated in Scenario 3: 15`
   - `Node latencies: {'parse_and_detect': 18.6, 'compare_long_term_memory': 1.2, 'rag_policy_audit': 10405.5, 'draft_and_persist': 13308.7}`
4. **Scenario 4 — All-Rejected Branch — PASS**
   - Resumed fresh thread `p4-reject` rejecting all 4 items -> routed to `END` with `drafts=0`.
5. **Cleanup, Line Counts & Git Hygiene — PASS**
   - `Cleanup memory.db for phase4_verify: deleted=16, remaining=0`; temp checkpoint DB removed.
   - `src/*.py`: `config.py` (46), `graph.py` (284), `llm_client.py` (111), `memory.py` (180), `parser.py` (168), `rag.py` (138), `schemas.py` (80), `__init__.py` (0) — **TOTAL: 1007 total lines (852 non-blank)**.
   - `.gitignore` verified ignoring `.env`, `.data/`, `.data/memory.db`, and `.data/checkpoints.db`.

### Issues, Deviations & Decisions
- **Real-world Gemini `504` & Groq hardening:** Live testing caught three real SDK issues we fixed immediately in `src/llm_client.py`: (1) Gemini default `max_retries=6, timeout=None` caused multi-minute hangs on `504 DEADLINE_EXCEEDED`, (2) Groq default tool-calling omitted `reasoning` once (`tool_use_failed`), fixed by `method="json_schema"`, and (3) Groq free-tier 8,000 TPM burst limit fixed with `max_retries=3`.
- **Minor prompt polish note for Phase 5:** Both dispute drafts in Scenario 3 cited `RBI-3.1` in `draft.cited_clause` instead of the substantive policy clause (`BFS-1.2` / `BFS-1.1`). Worth tightening the `draft_and_persist` prompt in Phase 5 if evals assert exact substantive clause matching.
- **LangSmith `403` still present:** Background ingest logged `403 Forbidden` against `https://eu.api.smith.langchain.com/runs/multipart` — address `LANGSMITH_API_KEY` / workspace scope at the start of Phase 5.
- **No Phase 5/6 files created:** `evals/` and `app.py` remain untouched.

### Exact Next Step
Start **Phase 5 — LangSmith Observability & Offline Eval Suite**: resolve the LangSmith `403` key/endpoint scope so trace trees upload cleanly, create `evals/test_cases.json` (12 ground-truth cases), and build `evals/run_eval.py` measuring citation groundedness, dispute classification accuracy, and loop/latency bounds.

---

## [Step 05 — LangSmith Observability & 12-Case Offline Eval Suite]

- **Date:** 2026-12-25
- **Status:** PASS — Ready for Phase 6

### What Was Done
I resolved the LangSmith region endpoint (`https://aws.api.smith.langchain.com` authenticated cleanly with project `LedgerGuard-AI`), fixed `draft.cited_clause` enforcement in `src/graph.py`, created the 12-case ground-truth evaluation dataset, and ran both tagged end-to-end parent traces and the LangSmith SDK offline evaluation suite:

- **`src/graph.py`:** Tightened `draft_and_persist` prompt + deterministic guard so `draft["cited_clause"]` cites the substantive policy clause from `PolicyVerdict` (e.g., `BFS-1.1`, `BFS-1.2`) rather than substituting `RBI-3.1`, while preserving all 6 mandatory `RBI-3.1` fields inside `body`.
- **`evals/test_cases.json`:** 12 ground-truth scenarios covering all clauses across `bank_fee_schedule.md`, `forex_and_card_fees.md`, and `chargeback_and_rbi_rules.md` (6 disputable, 5 non-disputable, 1 ambiguous `needs_review` retry-loop case).
- **`evals/run_eval.py`:** Idempotently upserts dataset `LedgerGuard-AI-Eval-12`, runs Part A (2 tagged E2E parent traces on Month 1 & Month 2 pause/resume) and Part B (`langsmith.evaluate(..., max_concurrency=1)` with `citation_groundedness`, `classification_accuracy`, and `loop_and_latency_bound` evaluators), and saves `evals/eval_results.json`.
- **`evals/eval_results.json`:** Committed lightweight summary artifact with per-case and aggregate metrics for `README.md` / resume bullets.

### Verification Commands & Results
1. **LangSmith Pre-Flight Auth Probe — PASS**
   - `LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com` | `LANGSMITH_PROJECT=LedgerGuard-AI` | zero `403` errors.
   - Created project `LedgerGuard-AI` (`id=755cc0d2-1731-465b-b43b-ee5d5630e4a7`).
2. **Part A — 2 End-to-End Parent Traces (`.venv\Scripts\python.exe -u -m evals.run_eval`) — PASS**
   - Gemini hit a real `503 UNAVAILABLE` demand spike; automatic failover switched cleanly to Groq (`openai/gpt-oss-120b`).
   - Month 1 baseline completed cleanly (`0` flags, `16` baselines).
   - Month 2 paused (`4` flags) -> resumed approving `FLAG-001` & `FLAG-002` -> `2` drafts.
   - `Draft cited_clause map: {'FLAG-001': 'BFS-1.2', 'FLAG-002': 'BFS-1.1'}`
   - Cleanup: `eval_trace_user` deleted `16` rows, `0` remaining.
3. **Part B — 12-Case LangSmith Offline Eval (`ledgerguard-p5-60890f7f`) — PASS (exit code `0`)**
   - **Citation Groundedness:** **`100.0%` (12/12)**
   - **Classification Accuracy:** **`100.0%` (12/12)**
   - **Non-Disputable False Positives:** **`0`** (target: `0`)
   - **Max Retry Count:** **`1`** (strictly `<= 1`; `EVAL-01`–`EVAL-11` passed on first pass `retry=0`, ambiguous `EVAL-12` retried once `retry=1` -> `needs_review`)
   - **p50 / p95 Latency (ms):** **`7474.6 / 19158.6`**
   - **Active Provider / Failover:** **`groq / True`**
   - **Token Usage (prompt/completion/total):** **`47,632 / 28,584 / 76,216`**
   - **LangSmith Experiment URL:** `https://aws.smith.langchain.com/o/352a12ca-9d8e-4900-b7c9-18bd64eba006/projects/p/c32d5719-f939-40db-a9d2-43befc1ad0b6`
   - **LangSmith Compare URL:** `https://aws.smith.langchain.com/o/352a12ca-9d8e-4900-b7c9-18bd64eba006/datasets/e9989805-dbc1-4604-a448-5a747d211fea/compare?selectedSessions=c32d5719-f939-40db-a9d2-43befc1ad0b6`

### Issues, Deviations & Decisions
- **Deprecation warning noted (non-blocking):** `langsmith` logged a `LangSmithDeprecationWarning` noting `client.list_runs()` will be removed after Feb 15, 2027 (migrate to `client.runs.query()` later if upgrading SDK).
- **No Phase 6 files created:** `app.py` and `requirements.txt` remain deferred to Phase 6.

### Exact Next Step
Start **Phase 6 — 3-Step Streamlit Wizard & Deployment**: build `app.py` (Step 1 Upload + 1-click sample buttons, Step 2 Live Audit & HITL Approval Gate with Approve/Edit/Reject + failover banner, Step 3 Dispute Drafts, Memory Baseline table & Telemetry card + sidebar Reset Demo Memory button), generate a clean Linux-compatible `requirements.txt`, test locally, and prepare for Streamlit Community Cloud deploy.

---

## [Step 06 — 3-Step Streamlit Wizard, Deprecation Cleanup & Cloud Readiness]

- **Date:** 2026-12-26
- **Status:** PASS — Ready for Streamlit Community Cloud Deployment

### What Was Done
I completed the full 6-phase LedgerGuard AI build by migrating LangSmith run queries off deprecated APIs, building the executive 3-step Streamlit wizard, creating a cloud-safe `requirements.txt`, and writing a portfolio-ready `README.md`:

- **`evals/run_eval.py`:** Replaced deprecated `client.list_runs(...)` with SmithDB-backed async `client.runs.query(project_ids=[project_id], is_root=False, selects=["ID", "PROMPT_TOKENS", "COMPLETION_TOKENS", "TOTAL_TOKENS"])` wrapped via `asyncio.run(...)`. Zero `LangSmithDeprecationWarning`s!
- **`app.py`:** Executive fintech 3-step wizard (`load_secrets()` called before LangChain/LangGraph imports):
  - **Sidebar:** User profile ID (`demo_user`), `thread_id`, live recurring baseline count, LLM provider/failover badge, **"Reset Demo Memory"** button, and Phase 5 Eval Trust Card.
  - **Failover Alerts:** Prominent `st.warning` banner + one-shot `st.toast` whenever `telemetry["failover_triggered"]` is `True`.
  - **Step 1 — Upload Statement:** CSV drag-and-drop uploader + 1-click *"Load Month 1 Baseline"* and *"Load Month 2 Anomaly Statement"* buttons + preview table + *"Run Statement Audit"*.
  - **Step 2 — Live Audit & Approval Gate:** Clean-statement fast path (0 anomalies -> baselines saved) AND paused `__interrupt__` HITL cards with KPI metrics, clause citations, verbatim quotes, **Approve/Reject checkboxes**, optional **Edit Notes**, and **"Resume & Draft Approved Disputes"** (`Command(resume=...)`).
  - **Step 3 — Dispute Drafts & Telemetry:** Copyable `RBI-3.1` email drafts + `.txt` download buttons, updated SQLite recurring baseline table, telemetry/latency card, and *"Audit Another Statement"* button.
  - Updated deprecated Streamlit `use_container_width=True` to `width="stretch"` across all 12 call sites.
- **`requirements.txt`:** Clean 14-package cross-platform list with zero Windows-only dependencies.
- **`README.md`:** Portfolio-ready documentation with problem/solution, Mermaid 5-node LangGraph diagram, stack table, non-negotiable rules, Phase 5 verified eval metrics (including exact de-duplicated leaf-span token counts), local setup, and Streamlit Community Cloud deployment guide.

### Verification Commands & Results
1. **Deprecation removal & syntax compile — PASS**
   - Confirmed zero occurrences of `list_runs` in `evals/run_eval.py`.
   - `python -m py_compile evals/run_eval.py app.py` — exit code `0`.
2. **Live SmithDB `client.runs.query` check (`ledgerguard-p5-60890f7f`) — PASS**
   - `runs.query result: {'prompt_tokens': 11908, 'completion_tokens': 7146, 'total_tokens': 19054, 'count': 77}`
   - `LangSmith deprecation warnings: 0`
   - *(Insight: legacy `list_runs(is_root=False)` had rolled up nested parent spans 4× = 76,216; SmithDB `runs.query` reports exact non-double-counted leaf LLM tokens = 19,054.)*
3. **Streamlit `AppTest` smoke test — PASS**
   - Initial render, `Load Month 1 Baseline`, `Reset Demo Memory`, and post-`width="stretch"` re-verify all passed with zero exceptions.
4. **Headless Streamlit boot & health check — PASS**
   - Launched `streamlit run app.py --server.headless true --server.port 8501`.
   - `http://localhost:8501/_stcore/health` returned `HTTP 200 | body='ok'`.
   - Clean shutdown with zero tracebacks.
5. **`requirements.txt` & Git hygiene — PASS**
   - 14 packages, zero Windows-only (`win32`/`pywin`) dependencies.
   - `.gitignore` verified ignoring `.env`, `.streamlit/secrets.toml`, `.data/`, `.data/memory.db`, and `.venv/`.

### Issues, Deviations & Decisions
- Replaced Streamlit's deprecated `use_container_width=True` with `width="stretch"` (12 occurrences) after spotting the deprecation notice during `AppTest`.
- Kept `README.md` token count aligned with SmithDB's exact leaf-LLM-span count (`19,054` tokens).

### Exact Next Step
Deploy to **Streamlit Community Cloud** (`share.streamlit.io` → repo `Engg-Abhinav/LedgerGuard-AI`, branch `main`, main file `app.py`), paste TOML secrets (`GOOGLE_API_KEY`, `GROQ_API_KEY`, `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_ENDPOINT="https://aws.api.smith.langchain.com"`, `LANGSMITH_PROJECT="LedgerGuard-AI-Prod"`), and run the live Month 1 → Month 2 → Approve/Resume smoke test.

---

## [Step 07 — Executive Fintech Multi-Page UI, README Showcase & Live Deployment]

- **Date:** 2026-12-26
- **Status:** PASS — Production Release Pushed to `origin main`

### What Was Done
I upgraded the frontend into a full-width, dark-mode **5-Page Executive Fintech Interface**, verified every flow and visual detail in the Antigravity browser at `1440×900`, captured 5 portfolio screenshots, polished the documentation with live demo badges and embedded images, and kept all backend logic (`src/*`, `evals/*`, `requirements.txt`) completely untouched:

- **`.streamlit/config.toml` & `ui/theme.py`:** Deep obsidian-navy `#060913` dark theme with animated CSS aurora mesh + subtle `48px` architectural grid, idempotent cursor-reactive HTML5 `<canvas id="lg-interactive-bg">` constellation background (`pointer-events: none; z-index: 0`), glassmorphic top navigation bar (`render_top_navbar`) replacing the legacy left sidebar, floating `⚙ Workspace · N` popover (profile ID, baseline count, thread ID, Phase 5 trust badge, LangSmith link, and `Reset Demo Memory`), global failover banner (`render_failover_banner`), and minimal footer strip (`render_footer`).
- **`app.py` + 5 connected `ui/` pages:**
  - `ui/home.py`: Executive Command Center hero, live KPI cards, 5-node pipeline strip, and 30-second guided demo launch.
  - `ui/audit_studio.py`: 3-step interactive HITL wizard with clean Month 1 completion card, paused Month 2 `interrupt()` review cards, Approve/Edit/Reject controls, and `.txt` single + bundle export.
  - `ui/memory_vault.py`: Live SQLite recurring baseline KPIs, search filter, full-width table, and Altair horizontal bar chart polished with `padding={"right": 34}` so rightmost axis ticks (`22,000` / `24,000`) never clip.
  - `ui/policy_library.py`: Tabbed bank/RBI policy viewer + live 768d FAISS search playground with 2×2 preset chips and bold Markdown chunk rendering.
  - `ui/telemetry_evals.py`: Live session provider/latency telemetry + verified Phase 5 12/12 eval dashboard with unclipped `st.pills` eligibility filters and `19,054` exact leaf-LLM tokens.
- **`docs/screenshots/`:** Captured 5 crisp `1440×900` screenshots via Antigravity browser:
  - `01_home_command_center.png`
  - `02_audit_hitl_gate.png` (live paused Month 2 HITL gate with 4 flagged anomalies after automatic Gemini-to-Groq failover!)
  - `03_memory_vault.png` (16 persisted baselines + unclipped Altair chart)
  - `04_policy_rag_search.png` (`Min balance ₹590` → `#1 Match Clause BFS-1.1`)
  - `05_telemetry_evals.png` (12/12 benchmark + `st.pills` filters + results table)
- **`README.md`:** Added Shields.io badges, prominent **Live Demo** box (`https://ai-ledgerguard.streamlit.app/`) with 3-step recruiter quick-start, embedded **Interface Showcase** gallery, 5-page architecture table, Mermaid 5-node flow, engineering rules, and verified Phase 5 metrics.

### Verification & Release Results
- **Live Production URL:** `https://ai-ledgerguard.streamlit.app/` (verified with `LedgerGuard-AI-Prod` LangSmith traces).
- **Static Compile & `AppTest`:** `py_compile` and `AppTest` passed with zero exceptions across `app.py` and all 6 `ui/*.py` modules; `http://localhost:8501/_stcore/health` returned `200 ok`.
- **Antigravity Browser Verification (`1440×900`):** All 5 pages verified with zero console errors, zero `stException` boxes, zero left sidebar (`count=0`), single idempotent `<canvas id="lg-interactive-bg">` (`count=1` across page switches), live Month 1 → Month 2 pause verified, Altair `22,000`/`24,000` ticks unclipped, and `Reset Demo Memory` verified (`demo_user` baselines back to `0`).
- **GitHub Metadata (`gh` CLI):** Checked `gh` CLI availability; not installed locally — noted manual **About → Website** update (`https://ai-ledgerguard.streamlit.app/`).
- **Hard Boundary Check:** `src/*`, `evals/*`, and `requirements.txt` remain 100% untouched.

### Exact Next Step
Project release v1.0 is live and published on `origin main`. Optional follow-up: paste `https://ai-ledgerguard.streamlit.app/` and topics (`langgraph`, `langchain`, `rag`, `langsmith`, `streamlit`, `fintech`, `ai-agents`) into GitHub **About → Website**.

---

## [Step 08 — Multi-User Auth (Google OIDC + Email/Password + Guest Demo) & Neon Serverless Postgres]

- **Date:** 2026-12-27
- **Status:** PASS — Pushed to `origin main` for Streamlit Cloud Production Smoke Test

### What Was Done
I added zero-cost multi-user authentication and a dual-backend **Neon Serverless Postgres + Local SQLite** storage layer while keeping core LangGraph orchestration, parser, RAG, LLM failover, schemas, and evals completely untouched:

- **Dependencies, Schema & Config:**
  - `requirements.txt`: Upgraded to `streamlit[auth]>=1.66.0`, added `psycopg[binary]>=3.2.0` and `altair>=5.0.0`.
  - `neon_schema.sql`: Added Postgres schema reference for `users`, `recurring_baselines`, and `audit_history`.
  - `.env.example`: Added `DATABASE_URL=""` and commented `[auth]` Google OIDC TOML template.
  - `src/config.py`: Added `DATABASE_URL` to `SECRET_KEYS` plus `get_database_url()`, `is_postgres_configured()`, and `is_google_oidc_configured()`.
- **Dual-Backend Storage & Auth Service:**
  - `src/memory.py`: Short-lived `psycopg` connections for Neon Serverless Postgres (`CREATE TABLE IF NOT EXISTS` auto-bootstrap once per process, strict `WHERE user_id = %s` scoping, automatic SQLite fallback on error). Preserved all 4 original signatures and added `log_audit_run()`, `get_audit_history()`, `get_storage_backend_label()`, `fetch_user_by_email()`, and `insert_user_record()`.
  - `src/auth.py`: Native Google OIDC (`st.login`/`st.logout`), stdlib salted PBKDF2-SHA256 (`260,000` rounds) + constant-time `hmac.compare_digest` email auth, `GUEST_ACCOUNT`, `sync_account_session()` (wipes in-flight audit state on user switch), and `sign_out_account()`.
- **Matching Executive Fintech Auth UI:**
  - `ui/auth.py`: Centered dark-glass `Sign In / Create Account` card (`Continue with Google` + Email tabs + `Continue in Guest Demo Mode →`) and authenticated `Account & Private Vault` profile view with personal audit history.
  - `ui/theme.py`, `app.py`, `ui/home.py`, `ui/audit_studio.py`, `ui/memory_vault.py`: Auth-aware navbar popover (`Guest · N` vs. locked `● <FirstName> · N` private vault), hidden `"account"` route in `st.navigation`, `log_audit_run()` persistence on completed audits, and **Recent Audit History** table in Memory Vault.
- **`README.md`:** Documented multi-user auth, Neon Serverless Postgres dual backend, and updated Streamlit Cloud `st.secrets` TOML snippet (`DATABASE_URL` + `[auth]`).

### Verification Results
- **`py_compile`:** PASS across `app.py`, `src/{config,auth,memory}.py`, and all 7 `ui/*.py` modules.
- **Auth & Cross-User Isolation Unit Test (temp SQLite DB):** PASS — PBKDF2 64-char hex hash, duplicate signup & wrong password rejected, Alice (`16` baselines, `1` audit run) strictly isolated from Bob (`0` baselines, `0` audit runs), session state wiped on user switch and sign-out.
- **Parser Regression (`python -m src.parser`):** PASS — `Flagged Items (3 | Total: INR 1747.50)`.
- **`AppTest` Initial Render:** PASS — zero exceptions, all nav & auth buttons present.
- **Antigravity Local Browser Verification (`1440×900`):** PASS (6/6) — Guest mode landing, Auth page card, Alice signup & locked navbar pill (`● Alice · 16`), Alice Month 1 (`16` baselines + `1` audit history row), Bob signup showing `0` baselines & `0` audit history rows, and clean sign-out. Zero console errors.
- **Test User Cleanup:** Deleted `2` test users, `16` baselines, and `1` history row from `.data/memory.db` (`0` remaining).

### Exact Next Step
Wait ~75–90s for Streamlit Community Cloud to redeploy `main`, then execute live production smoke checks (`Neon Cloud Postgres` badge active, `Continue with Google` enabled, temporary email signup + Neon reload persistence + cleanup) on `https://ai-ledgerguard.streamlit.app/`.

---

## [Step 08B — Popover Auto-Close & Responsive Navbar Polish]

- **Date:** 2026-12-27
- **Status:** PASS — Pushed to `origin main` for Streamlit Cloud Check

### What Was Done
I fixed the top-right account popover staying open after clicks/auth transitions and eliminated center navbar tab ellipsis on narrower `1024px–1366px` laptop viewports:

- **`ui/theme.py`:**
  - Switched the account trigger to Streamlit's stateful popover API (`st.popover(..., key="nav_account_popover", on_change="rerun", width="stretch")`).
  - Added a pre-render auto-close guard consuming `_close_account_popover` and checking `_last_nav_page` / `_last_nav_user_id` before instantiating `st.popover(...)` (avoiding `StreamlitWidgetAlreadyInstantiatedError`).
  - Wired all popover action buttons (`Sign In / Create Account`, `Account & History`, `Reset Demo Memory`, `Reset My Vault`, `Sign Out`) to `_queue_popover_action(action)` `on_click` callbacks that close the popover immediately and execute the deferred action cleanly right after the popover block.
  - Rebalanced navbar column ratios to `[1.55, 0.80, 1.24, 1.32, 1.04, 1.08, 1.05, 1.18]` with compact padding, `clamp(0.73rem, 0.86vw, 0.87rem)` typography, `white-space: nowrap`, and glassmorphic `[data-testid="stPopoverBody"]` styling (`min-width: 280px`).
- **`src/auth.py`:** Set `session_state["_close_account_popover"] = True` inside `sync_account_session()` (when `user_id` changes) and `sign_out_account()` so post-render auth actions safely close the popover on the next rerun without mutating an instantiated widget key.

### Verification Results
- **`py_compile` & `AppTest`:** PASS (`app.py`, `src/auth.py`, `ui/theme.py`, `ui/auth.py`).
- **Local Browser Verification (`http://localhost:8501`):**
  - `1440×900` popover auto-close: **PASS** — `Guest · 0` → `Sign In / Create Account` closed popover (`count=0`) on `/auth`; `Create Account` (`poptest@ledgerguard.test`) landed on Home as `● Pop · 0` with zero errors & closed popover; `Sign Out` returned to `Guest · 0` on Home with closed popover (`count=0`).
  - `1024×768` narrow navbar check: **PASS** — All 5 center tabs (`Home`, `Audit Studio`, `Memory Vault`, `Policy KB`, `Telemetry`) rendered in full with zero ellipsis and `+9.6px` to `+19.4px` horizontal gaps.
- **Cleanup:** Deleted `poptest@ledgerguard.test` from local `.data/memory.db` (`remaining=0`) and stopped local Streamlit server.
- **Hard Boundary Check:** `src/graph.py`, `src/parser.py`, `src/rag.py`, `src/llm_client.py`, `src/schemas.py`, and `evals/*` remain untouched.

### Exact Next Step
Wait ~45s for Streamlit Cloud to redeploy `https://ai-ledgerguard.streamlit.app/`, then verify popover auto-close and untruncated navbar tabs at both `1440×900` and `1024×768` live.

---

## [Step 09 — README Showcase Refresh, Live Production Screenshots & Demo Badges]

- **Date:** 2026-12-27
- **Status:** PASS — Final Production Docs & Gallery Pushed to `origin main`

### What Was Done
I captured 6 fresh, full-viewport (`1440×900`) production screenshots directly from `https://ai-ledgerguard.streamlit.app/` in **Guest Demo Mode** (creating zero production email accounts), replaced the 5 older local PNGs in `docs/screenshots/`, upgraded `README.md` into a flagship portfolio showcase, and verified live Guest sandbox cleanup:

- **`docs/screenshots/` (6 fresh live production PNGs, all valid PNG headers & >160 KB):**
  - `01_home_dashboard.png` (`212,754` bytes / `207.8 KB`) — Live Home dashboard with clean top navbar, Guest Demo pill, hero, KPIs, and 5-node pipeline.
  - `02_auth_vault_signin.png` (`169,632` bytes / `165.7 KB`) — Live `/auth` card with `Neon Cloud Postgres` pill, enabled `Continue with Google` OIDC button, Email tabs, and closed navbar popover.
  - `03_audit_hitl_gate.png` (`232,429` bytes / `227.0 KB`) — Live paused Month 2 HITL Approval Gate (`19` parsed, `4` leaks flagged, `₹2,372.50` total / `₹1,470.00` disputable, `BFS-1.2`, `BFS-1.1`).
  - `04_dispute_drafts.png` (`168,415` bytes / `164.5 KB`) — Live resumed Step 3 dispute drafts (`2` formal `RBI-3.1` email drafts, `₹1,470.00` total disputed, copyable & `.txt` export).
  - `05_memory_vault_history.png` (`178,026` bytes / `173.9 KB`) — Live Memory Vault Altair horizontal bar chart + **Recent Audit History** table showing both `month_1_baseline.csv` (`gemini`) and `month_2_anomalies.csv` (`groq` failover).
  - `06_telemetry_and_evals.png` (`170,265` bytes / `166.3 KB`) — Live Telemetry & Phase 5 eval dashboard (`100%` groundedness, `100%` accuracy, `0` false positives, `19,054` exact leaf tokens, `st.pills` filters).
- **`README.md`:** Added full Shields.io badge strip (`Live App`, `Python 3.12`, `LangGraph HITL`, `Gemini 3.8 + Groq Failover`, `Neon Postgres`, `Google OIDC + Email Auth`, `LangSmith Eval 100% (12/12)`, `Streamlit Cloud`), 30-second Guest Demo + Private Cloud Vault guide, complete Tech Stack table, refreshed 6-screenshot Live Product Walkthrough gallery, updated project tree (including `src/auth.py`, `ui/auth.py`, `neon_schema.sql`), preserved Phase 5 metrics (`$0.00` actual spend), and Streamlit Cloud Secrets snippet with `DATABASE_URL` above `[auth]`.

### Verification Results
- **Live Failover Observed During Capture:** Month 1 ran on `gemini-3.8-flash`; Month 2 automatically failed over to `openai/gpt-oss-120b` (Groq) on a real Gemini `504 DEADLINE_EXCEEDED`, demonstrating end-to-end production resilience.
- **Live Guest Cleanup:** Clicked `Reset Demo Memory` in the top-right popover — confirmed toast `Cleared 16 baseline(s) for Guest Demo.`, navbar badge reset to `Guest · 0`, and popover closed cleanly.
- **Screenshot & Link Validation:** Confirmed exactly 6 valid PNG files in `docs/screenshots/`, zero stale/unreferenced PNGs, and every `README.md` image link resolves cleanly to an existing file on disk.
- **Hard Boundary Check:** Zero edits to `app.py`, `src/*`, `ui/*`, `evals/*`, `requirements.txt`, or `neon_schema.sql`.

### Exact Next Step
Production release v2.0 (Multi-User Auth + Neon Postgres + Executive Fintech UI + Live README Showcase) is complete and published on `origin main`. Optional: remove `prod.smoke@ledgerguard.test` in Neon SQL Editor and add repo topics/website URL under GitHub **About**.
