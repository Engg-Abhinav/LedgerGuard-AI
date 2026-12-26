"""Dual-backend (Neon Serverless Postgres + Local SQLite) per-user memory store."""

from __future__ import annotations

import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from src.config import MEMORY_DB_PATH, get_database_url, is_postgres_configured
from src.parser import FEE_KEYWORD_RE
from src.schemas import FlaggedItem, Transaction

logger = logging.getLogger(__name__)
_PG_SCHEMA_INITIALIZED = False
_PG_UNAVAILABLE = False

_PG_SCHEMA_SQL = (
    """
    CREATE TABLE IF NOT EXISTS users (
        email TEXT PRIMARY KEY,
        user_id TEXT UNIQUE NOT NULL,
        display_name TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        salt TEXT NOT NULL,
        provider TEXT NOT NULL DEFAULT 'email',
        created_at TIMESTAMPTZ DEFAULT NOW()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS recurring_baselines (
        user_id TEXT NOT NULL,
        merchant TEXT NOT NULL,
        avg_amount DOUBLE PRECISION NOT NULL,
        last_seen_date TEXT NOT NULL,
        occurrence_count INTEGER NOT NULL DEFAULT 1,
        updated_at TIMESTAMPTZ DEFAULT NOW(),
        PRIMARY KEY (user_id, merchant)
    )
    """,
    """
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
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_audit_history_user_created ON audit_history (user_id, created_at DESC)",
)

_SQLITE_SCHEMA_SQL = (
    """
    CREATE TABLE IF NOT EXISTS users (
        email TEXT PRIMARY KEY,
        user_id TEXT UNIQUE NOT NULL,
        display_name TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        salt TEXT NOT NULL,
        provider TEXT NOT NULL DEFAULT 'email',
        created_at TEXT DEFAULT (datetime('now'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS recurring_baselines (
        user_id TEXT NOT NULL,
        merchant TEXT NOT NULL,
        avg_amount REAL NOT NULL,
        last_seen_date TEXT NOT NULL,
        occurrence_count INTEGER NOT NULL DEFAULT 1,
        PRIMARY KEY (user_id, merchant)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS audit_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        statement_name TEXT NOT NULL,
        rows_parsed INTEGER NOT NULL,
        leaks_found INTEGER NOT NULL,
        disputable_amount REAL NOT NULL,
        drafts_generated INTEGER NOT NULL,
        active_provider TEXT NOT NULL,
        created_at TEXT DEFAULT (datetime('now'))
    )
    """,
)


def _use_postgres(db_path: str | Path | None) -> bool:
    return db_path is None and not _PG_UNAVAILABLE and is_postgres_configured()


def get_storage_backend_label() -> str:
    """Return a user-friendly label for the active persistence backend."""
    if not _PG_UNAVAILABLE and is_postgres_configured():
        return "Neon Cloud Postgres"
    return "Local SQLite Vault"


def _sqlite_connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    target = Path(db_path) if db_path is not None else MEMORY_DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target))
    conn.row_factory = sqlite3.Row
    for stmt in _SQLITE_SCHEMA_SQL:
        conn.execute(stmt)
    return conn


def _pg_connect():
    global _PG_SCHEMA_INITIALIZED
    import psycopg
    from psycopg.rows import dict_row

    conn = psycopg.connect(get_database_url(), connect_timeout=10, row_factory=dict_row)
    if not _PG_SCHEMA_INITIALIZED:
        with conn.cursor() as cur:
            for stmt in _PG_SCHEMA_SQL:
                cur.execute(stmt)
        conn.commit()
        _PG_SCHEMA_INITIALIZED = True
    return conn


def _fallback_warn(op: str, exc: Exception) -> None:
    global _PG_UNAVAILABLE
    _PG_UNAVAILABLE = True
    logger.warning("Neon Postgres unavailable during %s (%s). Falling back to SQLite.", op, exc)


def _as_dict(txn: Transaction | dict[str, Any]) -> dict[str, Any]:
    return txn.model_dump() if isinstance(txn, Transaction) else dict(txn)


def _parse_date(date_str: str) -> datetime:
    return datetime.strptime(date_str, "%Y-%m-%d")


def fetch_user_by_email(email: str, db_path: str | Path | None = None) -> dict[str, Any] | None:
    """Look up a user record by normalized email across Postgres or SQLite."""
    if _use_postgres(db_path):
        try:
            with _pg_connect() as conn, conn.cursor() as cur:
                cur.execute(
                    "SELECT email, user_id, display_name, password_hash, salt, provider, created_at "
                    "FROM users WHERE email = %s",
                    (email,),
                )
                row = cur.fetchone()
                return dict(row) if row else None
        except Exception as exc:
            _fallback_warn("fetch_user_by_email", exc)

    with _sqlite_connect(db_path) as conn:
        row = conn.execute(
            "SELECT email, user_id, display_name, password_hash, salt, provider, created_at "
            "FROM users WHERE email = ?",
            (email,),
        ).fetchone()
    return dict(row) if row else None


def insert_user_record(
    email: str,
    user_id: str,
    display_name: str,
    password_hash: str,
    salt: str,
    provider: str = "email",
    db_path: str | Path | None = None,
) -> None:
    """Insert a new user record into Postgres or SQLite."""
    if _use_postgres(db_path):
        try:
            with _pg_connect() as conn, conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (email, user_id, display_name, password_hash, salt, provider) "
                    "VALUES (%s, %s, %s, %s, %s, %s)",
                    (email, user_id, display_name, password_hash, salt, provider),
                )
                conn.commit()
                return
        except Exception as exc:
            if "unique" in str(exc).lower() or "duplicate" in str(exc).lower():
                raise
            _fallback_warn("insert_user_record", exc)

    with _sqlite_connect(db_path) as conn:
        conn.execute(
            "INSERT INTO users (email, user_id, display_name, password_hash, salt, provider) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (email, user_id, display_name, password_hash, salt, provider),
        )
        conn.commit()


def get_baselines(user_id: str, db_path: str | Path | None = None) -> list[dict[str, Any]]:
    """Return stored recurring baselines for a user sorted by merchant."""
    if _use_postgres(db_path):
        try:
            with _pg_connect() as conn, conn.cursor() as cur:
                cur.execute(
                    "SELECT user_id, merchant, avg_amount, last_seen_date, occurrence_count "
                    "FROM recurring_baselines WHERE user_id = %s ORDER BY merchant",
                    (user_id,),
                )
                return [dict(r) for r in cur.fetchall()]
        except Exception as exc:
            _fallback_warn("get_baselines", exc)

    with _sqlite_connect(db_path) as conn:
        rows = conn.execute(
            "SELECT user_id, merchant, avg_amount, last_seen_date, occurrence_count "
            "FROM recurring_baselines WHERE user_id = ? ORDER BY merchant",
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def detect_memory_anomalies(
    user_id: str,
    transactions: list[Transaction | dict[str, Any]],
    hike_threshold_pct: float = 10.0,
    zombie_gap_days: int = 60,
    db_path: str | Path | None = None,
) -> list[FlaggedItem]:
    """Read-only comparison against prior baselines for >10% hikes and zombie charges."""
    baselines = {row["merchant"]: row for row in get_baselines(user_id, db_path=db_path)}
    if not baselines:
        return []

    flagged: list[FlaggedItem] = []
    for raw in transactions:
        txn = _as_dict(raw)
        if txn.get("type") != "DEBIT":
            continue
        merchant = txn["normalized_merchant"]
        base = baselines.get(merchant)
        if not base or base["avg_amount"] <= 0:
            continue

        amount = float(txn["amount"])
        prior_avg = float(base["avg_amount"])
        pct_change = round(((amount - prior_avg) / prior_avg) * 100.0, 2)
        gap_days = (_parse_date(txn["date"]) - _parse_date(base["last_seen_date"])).days

        if pct_change > hike_threshold_pct:
            flagged.append(
                FlaggedItem(
                    item_id=f"MEM-{len(flagged) + 1:03d}",
                    transaction_id=txn["transaction_id"],
                    date=txn["date"],
                    merchant=merchant,
                    raw_description=txn["description"],
                    amount=amount,
                    flag_type="price_hike",
                    reason=(
                        f"Recurring charge jumped +{pct_change:.2f}% vs. historical baseline "
                        f"(INR {prior_avg:.2f} -> INR {amount:.2f})."
                    ),
                    prior_amount=round(prior_avg, 2),
                    pct_change=pct_change,
                )
            )
        if gap_days >= zombie_gap_days:
            flagged.append(
                FlaggedItem(
                    item_id=f"MEM-{len(flagged) + 1:03d}",
                    transaction_id=txn["transaction_id"],
                    date=txn["date"],
                    merchant=merchant,
                    raw_description=txn["description"],
                    amount=amount,
                    flag_type="zombie_charge",
                    reason=(
                        f"Dormant recurring charge reappeared after {gap_days} days "
                        f"(last seen {base['last_seen_date']}, baseline INR {prior_avg:.2f})."
                    ),
                    prior_amount=round(prior_avg, 2),
                    pct_change=pct_change,
                )
            )
    return flagged


def update_baselines(
    user_id: str,
    transactions: list[Transaction | dict[str, Any]],
    db_path: str | Path | None = None,
) -> int:
    """Upsert non-fee DEBIT transactions into Postgres or SQLite recurring baselines."""
    debits = [
        _as_dict(raw)
        for raw in transactions
        if _as_dict(raw).get("type") == "DEBIT" and not FEE_KEYWORD_RE.search(_as_dict(raw)["description"])
    ]
    if not debits:
        return 0

    if _use_postgres(db_path):
        try:
            touched: set[str] = set()
            with _pg_connect() as conn, conn.cursor() as cur:
                for txn in debits:
                    merchant = txn["normalized_merchant"]
                    amount = float(txn["amount"])
                    txn_date = txn["date"]
                    cur.execute(
                        "SELECT avg_amount, last_seen_date, occurrence_count "
                        "FROM recurring_baselines WHERE user_id = %s AND merchant = %s",
                        (user_id, merchant),
                    )
                    row = cur.fetchone()
                    if row:
                        old_count = int(row["occurrence_count"])
                        new_count = old_count + 1
                        new_avg = round((float(row["avg_amount"]) * old_count + amount) / new_count, 2)
                        last_seen = max(str(row["last_seen_date"]), txn_date)
                        cur.execute(
                            "UPDATE recurring_baselines "
                            "SET avg_amount = %s, last_seen_date = %s, occurrence_count = %s, updated_at = NOW() "
                            "WHERE user_id = %s AND merchant = %s",
                            (new_avg, last_seen, new_count, user_id, merchant),
                        )
                    else:
                        cur.execute(
                            "INSERT INTO recurring_baselines (user_id, merchant, avg_amount, last_seen_date, occurrence_count) "
                            "VALUES (%s, %s, %s, %s, 1)",
                            (user_id, merchant, round(amount, 2), txn_date),
                        )
                    touched.add(merchant)
                conn.commit()
            return len(touched)
        except Exception as exc:
            _fallback_warn("update_baselines", exc)

    touched = set()
    with _sqlite_connect(db_path) as conn:
        for txn in debits:
            merchant = txn["normalized_merchant"]
            amount = float(txn["amount"])
            txn_date = txn["date"]
            row = conn.execute(
                "SELECT avg_amount, last_seen_date, occurrence_count "
                "FROM recurring_baselines WHERE user_id = ? AND merchant = ?",
                (user_id, merchant),
            ).fetchone()
            if row:
                old_count = int(row["occurrence_count"])
                new_count = old_count + 1
                new_avg = round((float(row["avg_amount"]) * old_count + amount) / new_count, 2)
                last_seen = max(str(row["last_seen_date"]), txn_date)
                conn.execute(
                    "UPDATE recurring_baselines "
                    "SET avg_amount = ?, last_seen_date = ?, occurrence_count = ? "
                    "WHERE user_id = ? AND merchant = ?",
                    (new_avg, last_seen, new_count, user_id, merchant),
                )
            else:
                conn.execute(
                    "INSERT INTO recurring_baselines (user_id, merchant, avg_amount, last_seen_date, occurrence_count) "
                    "VALUES (?, ?, ?, ?, 1)",
                    (user_id, merchant, round(amount, 2), txn_date),
                )
            touched.add(merchant)
        conn.commit()
    return len(touched)


def reset_user_memory(user_id: str, db_path: str | Path | None = None) -> int:
    """Delete all stored baselines for a user and return removed row count."""
    if _use_postgres(db_path):
        try:
            with _pg_connect() as conn, conn.cursor() as cur:
                cur.execute("DELETE FROM recurring_baselines WHERE user_id = %s", (user_id,))
                deleted = cur.rowcount or 0
                conn.commit()
                return deleted
        except Exception as exc:
            _fallback_warn("reset_user_memory", exc)

    with _sqlite_connect(db_path) as conn:
        cur = conn.execute("DELETE FROM recurring_baselines WHERE user_id = ?", (user_id,))
        conn.commit()
        return cur.rowcount


def log_audit_run(
    user_id: str,
    statement_name: str,
    rows_parsed: int,
    leaks_found: int,
    disputable_amount: float,
    drafts_generated: int,
    active_provider: str,
    db_path: str | Path | None = None,
) -> None:
    """Record a completed statement audit run in per-user audit history."""
    if _use_postgres(db_path):
        try:
            with _pg_connect() as conn, conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO audit_history "
                    "(user_id, statement_name, rows_parsed, leaks_found, disputable_amount, drafts_generated, active_provider) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (
                        user_id,
                        statement_name,
                        int(rows_parsed),
                        int(leaks_found),
                        round(float(disputable_amount), 2),
                        int(drafts_generated),
                        active_provider,
                    ),
                )
                conn.commit()
                return
        except Exception as exc:
            _fallback_warn("log_audit_run", exc)

    with _sqlite_connect(db_path) as conn:
        conn.execute(
            "INSERT INTO audit_history "
            "(user_id, statement_name, rows_parsed, leaks_found, disputable_amount, drafts_generated, active_provider) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                user_id,
                statement_name,
                int(rows_parsed),
                int(leaks_found),
                round(float(disputable_amount), 2),
                int(drafts_generated),
                active_provider,
            ),
        )
        conn.commit()


def get_audit_history(
    user_id: str,
    limit: int = 10,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return recent completed audit runs for a specific user."""
    if _use_postgres(db_path):
        try:
            with _pg_connect() as conn, conn.cursor() as cur:
                cur.execute(
                    "SELECT id, statement_name, rows_parsed, leaks_found, disputable_amount, "
                    "drafts_generated, active_provider, created_at "
                    "FROM audit_history WHERE user_id = %s ORDER BY created_at DESC LIMIT %s",
                    (user_id, int(limit)),
                )
                rows = []
                for r in cur.fetchall():
                    d = dict(r)
                    d["created_at"] = str(d.get("created_at", ""))[:19]
                    rows.append(d)
                return rows
        except Exception as exc:
            _fallback_warn("get_audit_history", exc)

    with _sqlite_connect(db_path) as conn:
        rows = conn.execute(
            "SELECT id, statement_name, rows_parsed, leaks_found, disputable_amount, "
            "drafts_generated, active_provider, created_at "
            "FROM audit_history WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, int(limit)),
        ).fetchall()
    return [dict(row) for row in rows]
