"""SQLite cross-session long-term memory for recurring-bill baselines."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from src.config import MEMORY_DB_PATH
from src.parser import FEE_KEYWORD_RE
from src.schemas import FlaggedItem, Transaction


def _connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    target = Path(db_path) if db_path is not None else MEMORY_DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target))
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS recurring_baselines (
            user_id TEXT NOT NULL,
            merchant TEXT NOT NULL,
            avg_amount REAL NOT NULL,
            last_seen_date TEXT NOT NULL,
            occurrence_count INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY (user_id, merchant)
        )
        """
    )
    return conn


def _as_dict(txn: Transaction | dict[str, Any]) -> dict[str, Any]:
    return txn.model_dump() if isinstance(txn, Transaction) else dict(txn)


def _parse_date(date_str: str) -> datetime:
    return datetime.strptime(date_str, "%Y-%m-%d")


def get_baselines(user_id: str, db_path: str | Path | None = None) -> list[dict[str, Any]]:
    """Return stored recurring baselines for a user sorted by merchant."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT user_id, merchant, avg_amount, last_seen_date, occurrence_count
            FROM recurring_baselines
            WHERE user_id = ?
            ORDER BY merchant
            """,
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
    """Upsert non-fee DEBIT transactions into SQLite recurring baselines."""
    touched: set[str] = set()
    with _connect(db_path) as conn:
        for raw in transactions:
            txn = _as_dict(raw)
            if txn.get("type") != "DEBIT":
                continue
            if FEE_KEYWORD_RE.search(txn["description"]):
                continue
            merchant = txn["normalized_merchant"]
            amount = float(txn["amount"])
            txn_date = txn["date"]
            row = conn.execute(
                """
                SELECT avg_amount, last_seen_date, occurrence_count
                FROM recurring_baselines
                WHERE user_id = ? AND merchant = ?
                """,
                (user_id, merchant),
            ).fetchone()
            if row:
                old_count = int(row["occurrence_count"])
                new_count = old_count + 1
                new_avg = round((float(row["avg_amount"]) * old_count + amount) / new_count, 2)
                last_seen = max(str(row["last_seen_date"]), txn_date)
                conn.execute(
                    """
                    UPDATE recurring_baselines
                    SET avg_amount = ?, last_seen_date = ?, occurrence_count = ?
                    WHERE user_id = ? AND merchant = ?
                    """,
                    (new_avg, last_seen, new_count, user_id, merchant),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO recurring_baselines (user_id, merchant, avg_amount, last_seen_date, occurrence_count)
                    VALUES (?, ?, ?, ?, 1)
                    """,
                    (user_id, merchant, round(amount, 2), txn_date),
                )
            touched.add(merchant)
        conn.commit()
    return len(touched)


def reset_user_memory(user_id: str, db_path: str | Path | None = None) -> int:
    """Delete all stored baselines for a user and return removed row count."""
    with _connect(db_path) as conn:
        cur = conn.execute("DELETE FROM recurring_baselines WHERE user_id = ?", (user_id,))
        conn.commit()
        return cur.rowcount
