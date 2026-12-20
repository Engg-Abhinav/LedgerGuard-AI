"""Pure deterministic Pandas statement parser and anomaly detector."""

from __future__ import annotations

import io
import re
import sys
from pathlib import Path
from typing import Any, IO

import pandas as pd

from src.schemas import FlaggedItem, Transaction

REQUIRED_COLUMNS = ("transaction_id", "date", "description", "amount", "type")
RAIL_PREFIX_RE = re.compile(
    r"^(?:UPI/(?:RAZORPAY|PAYU|STRIPE|CASHFREE|BILLDESK)\*|UPI/|POS/|ACH/|NEFT/|IMPS/)",
    re.IGNORECASE,
)
FEE_KEYWORD_RE = re.compile(
    r"\b(?:FEE|CHARGES|CHARGE|PENALTY|MARKUP|GST ON FEE|FOREX|DCC)\b",
    re.IGNORECASE,
)


def normalize_merchant(description: str) -> str:
    """Strip payment-rail/gateway prefixes and normalize casing and spacing."""
    cleaned = RAIL_PREFIX_RE.sub("", str(description).strip().upper())
    cleaned = cleaned.replace("*", " ")
    return re.sub(r"\s+", " ", cleaned).strip()


def _load_statement_df(source: str | Path | IO[str]) -> pd.DataFrame:
    if isinstance(source, Path):
        df = pd.read_csv(source, encoding="utf-8")
    elif isinstance(source, str):
        if "\n" in source or "," in source and not Path(source).exists():
            df = pd.read_csv(io.StringIO(source))
        else:
            df = pd.read_csv(source, encoding="utf-8")
    else:
        df = pd.read_csv(source)

    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required CSV columns: {missing}")

    df = df[list(REQUIRED_COLUMNS)].copy()
    if df.isna().any().any():
        raise ValueError("Statement CSV contains missing/NaN values.")

    df["transaction_id"] = df["transaction_id"].astype(str).str.strip()
    df["date"] = pd.to_datetime(df["date"].astype(str).str.strip(), format="%Y-%m-%d", errors="raise").dt.strftime("%Y-%m-%d")
    df["description"] = df["description"].astype(str).str.strip()
    df["amount"] = pd.to_numeric(df["amount"], errors="raise").astype(float).round(2)
    df["type"] = df["type"].astype(str).str.strip().str.upper()

    if (df["amount"] <= 0).any():
        raise ValueError("All transaction amounts must be positive.")
    if not set(df["type"].unique()).issubset({"DEBIT", "CREDIT"}):
        raise ValueError("Transaction type must be strictly DEBIT or CREDIT.")

    df["normalized_merchant"] = df["description"].apply(normalize_merchant)
    df["_parsed_date"] = pd.to_datetime(df["date"], format="%Y-%m-%d")
    return df.sort_values(["_parsed_date", "transaction_id"]).reset_index(drop=True)


def parse_and_detect_statement(
    source: str | Path | IO[str],
) -> tuple[list[Transaction], list[FlaggedItem], dict[str, Any]]:
    """Parse a CSV statement and deterministically flag 48h duplicates and bank fees."""
    df = _load_statement_df(source)
    transactions = [
        Transaction(
            transaction_id=r.transaction_id,
            date=r.date,
            description=r.description,
            normalized_merchant=r.normalized_merchant,
            amount=float(r.amount),
            type=r.type,
        )
        for r in df.itertuples(index=False)
    ]

    debits = df[df["type"] == "DEBIT"].copy()
    raw_flags: list[dict[str, Any]] = []

    # 1. Detect duplicate DEBITs: identical normalized merchant + exact amount within 48 hours (<= 2 days)
    for (_, amount), group in debits.groupby(["normalized_merchant", "amount"], sort=False):
        if len(group) < 2:
            continue
        group_sorted = group.sort_values(["_parsed_date", "transaction_id"])
        prev = group_sorted.iloc[0]
        for idx in range(1, len(group_sorted)):
            curr = group_sorted.iloc[idx]
            delta_days = (curr["_parsed_date"] - prev["_parsed_date"]).days
            if 0 <= delta_days <= 2:
                raw_flags.append(
                    {
                        "transaction_id": curr["transaction_id"],
                        "date": curr["date"],
                        "merchant": curr["normalized_merchant"],
                        "raw_description": curr["description"],
                        "amount": float(amount),
                        "flag_type": "duplicate_charge",
                        "reason": (
                            f"Duplicate debit within {delta_days * 24}h matching "
                            f"{prev['transaction_id']} ({prev['date']}, INR {float(amount):.2f})."
                        ),
                    }
                )
            else:
                prev = curr

    # 2. Detect explicit bank fee DEBIT line items
    fee_rows = debits[debits["description"].str.contains(FEE_KEYWORD_RE)]
    for r in fee_rows.itertuples(index=False):
        raw_flags.append(
            {
                "transaction_id": r.transaction_id,
                "date": r.date,
                "merchant": r.normalized_merchant,
                "raw_description": r.description,
                "amount": float(r.amount),
                "flag_type": "bank_fee",
                "reason": f"Bank fee/charge line item detected via deterministic keyword match: '{r.description}'.",
            }
        )

    raw_flags.sort(key=lambda item: (item["date"], item["transaction_id"]))
    flagged_items = [
        FlaggedItem(item_id=f"FLAG-{i:03d}", **entry)
        for i, entry in enumerate(raw_flags, start=1)
    ]

    summary_stats = {
        "total_transactions": len(transactions),
        "debit_count": int((df["type"] == "DEBIT").sum()),
        "credit_count": int((df["type"] == "CREDIT").sum()),
        "debit_total": round(float(df.loc[df["type"] == "DEBIT", "amount"].sum()), 2),
        "credit_total": round(float(df.loc[df["type"] == "CREDIT", "amount"].sum()), 2),
        "flagged_count": len(flagged_items),
        "duplicate_count": sum(1 for f in flagged_items if f.flag_type == "duplicate_charge"),
        "bank_fee_count": sum(1 for f in flagged_items if f.flag_type == "bank_fee"),
        "total_flagged_amount": round(sum(f.amount for f in flagged_items), 2),
    }
    return transactions, flagged_items, summary_stats


if __name__ == "__main__":
    csv_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/sample_statements/month_2_anomalies.csv")
    txns, flags, stats = parse_and_detect_statement(csv_path)

    print(f"=== Deterministic Parser Report: {csv_path} ===")
    print(
        f"Rows: {stats['total_transactions']} | Debits: {stats['debit_count']} (INR {stats['debit_total']:.2f}) | "
        f"Credits: {stats['credit_count']} (INR {stats['credit_total']:.2f})"
    )
    print("\n--- Normalized Merchants ---")
    for t in txns:
        print(f"{t.transaction_id} | {t.date} | {t.type:6s} | INR {t.amount:9.2f} | {t.normalized_merchant}")

    print(f"\n--- Flagged Items ({stats['flagged_count']} | Total: INR {stats['total_flagged_amount']:.2f}) ---")
    if not flags:
        print("None (0 anomalies flagged).")
    for f in flags:
        print(f"{f.item_id} | {f.transaction_id} | {f.date} | {f.flag_type:16s} | INR {f.amount:7.2f} | {f.reason}")
