-- LedgerGuard AI — Neon Serverless Postgres Schema Reference
-- Note: src/memory.py and src/auth.py auto-run CREATE TABLE IF NOT EXISTS
-- on first connection, so manual execution is optional.

CREATE TABLE IF NOT EXISTS users (
    email TEXT PRIMARY KEY,
    user_id TEXT UNIQUE NOT NULL,
    display_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    provider TEXT NOT NULL DEFAULT 'email',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS recurring_baselines (
    user_id TEXT NOT NULL,
    merchant TEXT NOT NULL,
    avg_amount DOUBLE PRECISION NOT NULL,
    last_seen_date TEXT NOT NULL,
    occurrence_count INTEGER NOT NULL DEFAULT 1,
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (user_id, merchant)
);

CREATE TABLE IF NOT EXISTS audit_history (
    id BIGSERIAL PRIMARY KEY,
    user_id TEXT NOT NULL,
    statement_name TEXT NOT NULL,
    rows_parsed INTEGER NOT NULL,
    leaks_found INTEGER NOT NULL,
    disputable_amount DOUBLE PRECISION NOT NULL,
    drafts_generated INTEGER NOT NULL,
    active_provider TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_history_user_created
    ON audit_history (user_id, created_at DESC);
