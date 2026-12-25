"""5-node LangGraph orchestrator with bounded RAG retry and SqliteSaver HITL."""

from __future__ import annotations

import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from src.config import CHECKPOINTS_DB_PATH
from src.llm_client import get_structured_llm
from src.memory import detect_memory_anomalies, update_baselines
from src.parser import parse_and_detect_statement
from src.rag import retrieve_policy_hits
from src.schemas import AuditState, DisputeDraft, PolicyVerdict

MAX_RAG_RETRIES = 1


def _init_telemetry(state: AuditState) -> dict[str, Any]:
    tel = dict(state.get("telemetry") or {})
    tel.setdefault("node_latencies_ms", {})
    tel.setdefault("retrieved_clauses_by_item", {})
    tel.setdefault("active_provider", "gemini")
    tel.setdefault("failover_triggered", False)
    tel.setdefault("failover_notice", "")
    tel.setdefault("failover_events", [])
    return tel


def _record_latency(tel: dict[str, Any], node: str, t0: float) -> None:
    tel.setdefault("node_latencies_ms", {})[node] = round((time.perf_counter() - t0) * 1000, 1)


def _build_query(item: dict[str, Any], broaden: bool = False) -> str:
    base = f"{item['flag_type'].replace('_', ' ')} {item['raw_description']} {item['reason']}"
    if not broaden:
        return base
    return (
        f"{base} bank fee waiver dispute window RBI auto-reversal TAT "
        "e-mandate recurring auto-debit silent price hike zombie charge DCC forex markup"
    )


def _normalize_decisions(raw: Any, flagged_items: list[dict[str, Any]]) -> dict[str, dict[str, str]]:
    source = raw if isinstance(raw, dict) else {}
    normalized: dict[str, dict[str, str]] = {}
    for item in flagged_items:
        iid = item["item_id"]
        entry = source.get(iid, "reject")
        if isinstance(entry, str):
            action, note = entry.strip().lower(), ""
        elif isinstance(entry, dict):
            action = str(entry.get("action", "reject")).strip().lower()
            note = str(entry.get("note", "")).strip()
        else:
            action, note = "reject", ""
        if action not in ("approve", "edit", "reject"):
            action = "reject"
        normalized[iid] = {"action": action, "note": note}
    return normalized


def parse_and_detect(state: AuditState) -> dict[str, Any]:
    """Node 1: Deterministic Pandas parsing, normalization, duplicates & fees."""
    t0 = time.perf_counter()
    source = state.get("csv_path") or state.get("csv_content")
    if not source:
        raise ValueError("AuditState requires either 'csv_path' or 'csv_content'.")
    txns, flags, stats = parse_and_detect_statement(source)
    tel = _init_telemetry(state)
    tel["summary_stats"] = stats
    _record_latency(tel, "parse_and_detect", t0)
    return {
        "raw_transactions": [t.model_dump() for t in txns],
        "flagged_items": [f.model_dump() for f in flags],
        "policy_verdicts": [],
        "retry_count": 0,
        "telemetry": tel,
    }


def compare_long_term_memory(state: AuditState) -> dict[str, Any]:
    """Node 2: Read-only SQLite baseline comparison for price hikes & zombie charges."""
    t0 = time.perf_counter()
    user_id = state.get("user_id", "default_user")
    raw_txns = state.get("raw_transactions") or []
    existing = list(state.get("flagged_items") or [])
    seen = {(i["transaction_id"], i["flag_type"]) for i in existing}
    mem_flags = detect_memory_anomalies(user_id, raw_txns)
    for flag in mem_flags:
        key = (flag.transaction_id, flag.flag_type)
        if key not in seen:
            existing.append(flag.model_dump())
            seen.add(key)

    tel = _init_telemetry(state)
    stats = dict(tel.get("summary_stats") or {})
    stats["flagged_count"] = len(existing)
    stats["memory_flag_count"] = sum(1 for i in existing if i["flag_type"] in ("price_hike", "zombie_charge"))
    stats["total_flagged_amount"] = round(sum(float(i["amount"]) for i in existing), 2)
    tel["summary_stats"] = stats
    _record_latency(tel, "compare_long_term_memory", t0)
    return {"flagged_items": existing, "telemetry": tel}


def rag_policy_audit(state: AuditState) -> dict[str, Any]:
    """Node 3: Policy-grounded RAG audit with max_retries=1 rewrite loop."""
    t0 = time.perf_counter()
    flagged = state.get("flagged_items") or []
    tel = _init_telemetry(state)
    if not flagged:
        _record_latency(tel, "rag_policy_audit", t0)
        return {"policy_verdicts": [], "retry_count": 0, "telemetry": tel}

    prior_verdicts = {v["item_id"]: v for v in (state.get("policy_verdicts") or [])}
    is_retry = bool(prior_verdicts)
    retry_count = MAX_RAG_RETRIES if is_retry else 0
    targets = [
        item for item in flagged
        if not is_retry
        or prior_verdicts.get(item["item_id"], {}).get("confidence") == "low"
        or prior_verdicts.get(item["item_id"], {}).get("eligibility") == "needs_review"
    ]

    llm = get_structured_llm(PolicyVerdict, telemetry=tel)
    for item in targets:
        iid = item["item_id"]
        query = _build_query(item, broaden=is_retry)
        hits = retrieve_policy_hits(query, k=3)
        clauses_text = "\n\n---\n\n".join(
            f"[SOURCE: {h['source']} | CLAUSE: {h['clause_id']} | SECTION: {h['section']}]\n{h['content']}"
            for h in hits
        )
        tel["retrieved_clauses_by_item"][iid] = [
            {"clause_id": h["clause_id"], "source": h["source"], "score": h["score"]}
            for h in hits
        ]
        prompt = (
            "You are LedgerGuard AI's policy compliance auditor. Evaluate dispute/waiver "
            "eligibility STRICTLY from the retrieved bank/RBI policy clauses below. "
            "Do NOT invent rules or perform arithmetic. Cite the exact clause ID (e.g., "
            "BFS-1.1, BFS-1.2, FX-2.1, FX-2.2, RBI-3.2), exact source_doc filename, and "
            "a verbatim policy_quote, and a concise reasoning field explaining how the clause applies. "
            "Mark confidence='low' or eligibility='needs_review' "
            "only if the retrieved clauses do not directly cover this charge.\n\n"
            f"FLAGGED ITEM:\n{item}\n\nRETRIEVED POLICY CLAUSES:\n{clauses_text}"
        )
        verdict = llm.invoke(prompt).model_dump()
        verdict["item_id"] = iid
        verdict["transaction_id"] = item["transaction_id"]
        prior_verdicts[iid] = verdict

    ordered = [prior_verdicts[item["item_id"]] for item in flagged if item["item_id"] in prior_verdicts]
    _record_latency(tel, "rag_policy_audit", t0)
    return {"policy_verdicts": ordered, "retry_count": retry_count, "telemetry": tel}


def route_after_rag(state: AuditState) -> str:
    verdicts = state.get("policy_verdicts") or []
    retry_count = int(state.get("retry_count") or 0)
    needs_retry = any(v.get("confidence") == "low" or v.get("eligibility") == "needs_review" for v in verdicts)
    if needs_retry and retry_count < MAX_RAG_RETRIES:
        return "rag_policy_audit"
    return "human_approval_gate"


def human_approval_gate(state: AuditState) -> dict[str, Any]:
    """Node 4: Pure HITL interrupt() gate with zero side effects before pause."""
    flagged = state.get("flagged_items") or []
    if not flagged:
        return {"human_decisions": {}}

    verdicts = {v["item_id"]: v for v in (state.get("policy_verdicts") or [])}
    summary = (state.get("telemetry") or {}).get("summary_stats") or {}
    payload = {
        "user_id": state.get("user_id", "default_user"),
        "summary": {
            "flagged_count": len(flagged),
            "total_flagged_amount": round(sum(float(i["amount"]) for i in flagged), 2),
            "debit_total": summary.get("debit_total"),
        },
        "items": [{**item, "verdict": verdicts.get(item["item_id"], {})} for item in flagged],
    }
    raw_decisions = interrupt(payload)
    return {"human_decisions": _normalize_decisions(raw_decisions, flagged)}


def route_after_approval(state: AuditState) -> str:
    flagged = state.get("flagged_items") or []
    if not flagged:
        return "draft_and_persist"
    decisions = state.get("human_decisions") or {}
    if any(d.get("action") in ("approve", "edit") for d in decisions.values()):
        return "draft_and_persist"
    return END


def draft_and_persist(state: AuditState) -> dict[str, Any]:
    """Node 5: Draft RBI-3.1 dispute emails for approved items & update SQLite memory."""
    t0 = time.perf_counter()
    user_id = state.get("user_id", "default_user")
    flagged = state.get("flagged_items") or []
    verdicts = {v["item_id"]: v for v in (state.get("policy_verdicts") or [])}
    decisions = state.get("human_decisions") or {}
    tel = _init_telemetry(state)

    approved = [item for item in flagged if decisions.get(item["item_id"], {}).get("action") in ("approve", "edit")]
    drafts: list[dict[str, Any]] = []
    if approved:
        llm = get_structured_llm(DisputeDraft, telemetry=tel)
        for item in approved:
            iid = item["item_id"]
            verdict = verdicts.get(iid, {})
            note = decisions.get(iid, {}).get("note", "")
            prompt = (
                "Draft a concise, formal bank dispute email compliant with Clause RBI-3.1. "
                "You MUST include all 6 mandatory RBI-3.1 fields inside `body`: (1) Transaction ID, "
                "(2) Transaction Date, (3) Exact Disputed Amount in INR, (4) Merchant/Fee Description, "
                "(5) Applicable Policy Clause ID, and (6) Specific Remedy Requested. "
                "For the `cited_clause` field, ALWAYS cite the substantive policy clause from "
                "POLICY VERDICT (`policy_clause`, e.g., BFS-1.1, BFS-1.2, FX-2.1, FX-2.2) — NOT RBI-3.1. "
                "Use the exact numbers provided—never alter math.\n\n"
                f"FLAGGED ITEM:\n{item}\n\nPOLICY VERDICT:\n{verdict}\n\nUSER EDIT NOTE:\n{note or 'None'}"
            )
            draft = llm.invoke(prompt).model_dump()
            draft["item_id"] = iid
            draft["transaction_id"] = item["transaction_id"]
            draft["disputed_amount"] = float(item["amount"])
            substantive = str(verdict.get("policy_clause") or "").strip()
            if substantive and substantive != "RBI-3.1" and str(draft.get("cited_clause") or "").strip() in ("", "RBI-3.1"):
                draft["cited_clause"] = substantive
            drafts.append(draft)

    updated_count = update_baselines(user_id, state.get("raw_transactions") or [])
    tel["baselines_updated"] = updated_count
    _record_latency(tel, "draft_and_persist", t0)
    return {"dispute_drafts": drafts, "telemetry": tel}


@contextmanager
def get_sqlite_checkpointer(db_path: str | Path | None = None) -> Iterator[SqliteSaver]:
    """Yield a SqliteSaver checkpointer and close its SQLite connection cleanly."""
    target = Path(db_path) if db_path is not None else CHECKPOINTS_DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    try:
        saver = SqliteSaver(conn)
        saver.setup()
        yield saver
    finally:
        conn.close()


def build_graph(checkpointer: SqliteSaver | None = None, checkpoint_db_path: str | Path | None = None):
    """Compile the 5-node LedgerGuard AI workflow with persistent SqliteSaver."""
    builder = StateGraph(AuditState)
    builder.add_node("parse_and_detect", parse_and_detect)
    builder.add_node("compare_long_term_memory", compare_long_term_memory)
    builder.add_node("rag_policy_audit", rag_policy_audit)
    builder.add_node("human_approval_gate", human_approval_gate)
    builder.add_node("draft_and_persist", draft_and_persist)

    builder.add_edge(START, "parse_and_detect")
    builder.add_edge("parse_and_detect", "compare_long_term_memory")
    builder.add_edge("compare_long_term_memory", "rag_policy_audit")
    builder.add_conditional_edges(
        "rag_policy_audit",
        route_after_rag,
        {"rag_policy_audit": "rag_policy_audit", "human_approval_gate": "human_approval_gate"},
    )
    builder.add_conditional_edges(
        "human_approval_gate",
        route_after_approval,
        {"draft_and_persist": "draft_and_persist", END: END},
    )
    builder.add_edge("draft_and_persist", END)

    if checkpointer is None:
        target = Path(checkpoint_db_path) if checkpoint_db_path is not None else CHECKPOINTS_DB_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(target), check_same_thread=False)
        checkpointer = SqliteSaver(conn)
        checkpointer.setup()
    return builder.compile(checkpointer=checkpointer)
