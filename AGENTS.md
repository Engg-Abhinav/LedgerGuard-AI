# LedgerGuard AI — Workspace Rules (`AGENTS.md`)

> Reference docs in this repo:
> - Architecture & contracts: [`ledgerguard_ai_blueprint.md`](ledgerguard_ai_blueprint.md)
> - Build & deployment roadmap: [`ledgerguard_ai_roadmap.md`](ledgerguard_ai_roadmap.md)
> - Session flight log: [`AI_LOG.md`](AI_LOG.md)

## 1. Non-Negotiable Engineering Rules

1. **Deterministic Math Only:** Never ask the LLM to sum balances, calculate percentage hikes, or detect exact duplicate amounts. Pandas handles 100% of arithmetic, parsing, merchant normalization, and duplicate detection; the LLM handles policy interpretation and dispute drafting.
2. **Strict Pydantic v2 Contracts:** Every LLM call must use `.with_structured_output(Schema)` so downstream graph nodes never parse raw unstructured strings.
3. **Pure `human_approval_gate` Before `interrupt()`:** When LangGraph resumes from `interrupt()`, it re-executes the interrupted node from its first line. Keep `human_approval_gate` dedicated strictly to pausing and routing, with **JSON-serializable payloads only** and **zero side effects** before the `interrupt()` / approval check.
4. **Hard RAG Retry Cap:** The RAG query-rewrite conditional edge is strictly bounded at `max_retries = 1` (`retry_count < 1`) to guarantee zero infinite loops.
5. **Zero Committed Secrets:** All API keys live in a git-ignored `.env` locally and Streamlit Community Cloud `st.secrets` in production. Never print, log, or commit secret values.

## 2. Architecture & Portability Rules

- **Single 5-Node LangGraph Flow:**
  ```text
  parse_and_detect -> compare_long_term_memory -> rag_policy_audit -> human_approval_gate -> draft_and_persist
  ```
  - `rag_policy_audit` has a single bounded rewrite loop (`retry_count < 1`).
  - `human_approval_gate` uses `interrupt()` backed by `SqliteSaver` (`langgraph.checkpoint.sqlite`) and resumes via `Command(resume=decisions)`.
  - `draft_and_persist` generates dispute drafts strictly for approved items and updates SQLite long-term memory.
- **Lean Modular Codebase:** Target ~500 lines of core logic across `src/` (`config.py`, `schemas.py`, `llm_client.py`, `parser.py`, `memory.py`, `rag.py`, `graph.py`). Do not over-engineer abstractions or split unnecessarily.
- **Dual-Load Secrets (`src/config.py`):** Load `.env` locally via `python-dotenv`, and fall back to `st.secrets` on Streamlit Community Cloud so LangChain and LangSmith read environment variables seamlessly in both environments.
- **Cloud-Safe SQLite Paths:** Store `checkpoints.db` and `memory.db` in `/tmp/ledgerguard/` on Linux (ephemeral Streamlit Cloud containers) and `./.data/` on Windows. Always ensure the target directory is created before opening SQLite connections.

## 3. Quota Failover & Alert Rule

- Primary LLM: `ChatGoogleGenerativeAI(model="gemini-3.8-flash", temperature=0)`.
- Fallback LLM: `ChatGroq(model="openai/gpt-oss-120b", temperature=0)`.
- Whenever `gemini-3.8-flash` hits token/rate limits (`429`), service unavailable (`503`), or model-not-found (`404`):
  1. **Automatically switch** to Groq (`openai/gpt-oss-120b`).
  2. **Record the failover event** in graph state `telemetry`.
  3. **Emit a clear user notification** explaining the provider switch — both in CLI logs and as a Streamlit UI alert/banner.

## 4. Mandatory AI Context Protocol

- **Start of every task:** ALWAYS read the **last logged entry** in `AI_LOG.md` first to sync on current state and next step. Read `ledgerguard_ai_blueprint.md` and `ledgerguard_ai_roadmap.md` whenever touching architecture or starting a new phase.
- **End of every task:** ALWAYS run the phase verification checks inside `.venv` and append a clear, plain-English entry to `AI_LOG.md` detailing:
  1. What was done (files created/modified).
  2. Exact commands run and pass/fail outputs.
  3. Any issues, deviations, or decisions made.
  4. The exact next step.
