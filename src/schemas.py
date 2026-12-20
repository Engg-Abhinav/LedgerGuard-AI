"""Strict Pydantic v2 data contracts and LangGraph shared state."""

from __future__ import annotations

from typing import Any, Literal, TypedDict
from pydantic import BaseModel, ConfigDict, Field


class Transaction(BaseModel):
    """Normalized bank statement transaction row."""

    model_config = ConfigDict(extra="forbid")

    transaction_id: str
    date: str
    description: str
    normalized_merchant: str
    amount: float = Field(gt=0)
    type: Literal["DEBIT", "CREDIT"]


class FlaggedItem(BaseModel):
    """Deterministic or memory-detected anomaly awaiting policy audit."""

    model_config = ConfigDict(extra="forbid")

    item_id: str
    transaction_id: str
    date: str
    merchant: str
    raw_description: str
    amount: float = Field(gt=0)
    flag_type: Literal["duplicate_charge", "bank_fee", "price_hike", "zombie_charge"]
    reason: str
    prior_amount: float | None = None
    pct_change: float | None = None


class PolicyVerdict(BaseModel):
    """RAG-grounded eligibility verdict for a single flagged item."""

    model_config = ConfigDict(extra="forbid")

    item_id: str
    transaction_id: str
    eligibility: Literal["disputable", "non_disputable", "needs_review"]
    policy_clause: str
    source_doc: str
    policy_quote: str
    reasoning: str
    confidence: Literal["high", "low"]


class DisputeDraft(BaseModel):
    """Formal clause-cited bank dispute email draft."""

    model_config = ConfigDict(extra="forbid")

    item_id: str
    transaction_id: str
    subject: str
    recipient: str
    body: str
    cited_clause: str
    disputed_amount: float = Field(gt=0)


class AuditState(TypedDict, total=False):
    """JSON-serializable shared state for the 5-node LangGraph workflow."""

    user_id: str
    csv_path: str
    csv_content: str
    raw_transactions: list[dict[str, Any]]
    flagged_items: list[dict[str, Any]]
    policy_verdicts: list[dict[str, Any]]
    retry_count: int
    human_decisions: dict[str, dict[str, Any]]
    dispute_drafts: list[dict[str, Any]]
    telemetry: dict[str, Any]
