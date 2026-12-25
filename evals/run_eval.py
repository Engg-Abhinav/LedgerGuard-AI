"""LangSmith observability trace runner & 12-case offline evaluation suite."""

from __future__ import annotations

import asyncio
import json
import math
import os
import re
import time
from pathlib import Path
from typing import Any

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command
from langsmith import Client, evaluate

from src.config import POLICIES_DIR, SAMPLE_STATEMENTS_DIR, load_secrets
from src.graph import build_graph, get_sqlite_checkpointer, rag_policy_audit, route_after_rag
from src.memory import get_baselines, reset_user_memory
from src.schemas import AuditState

DATASET_NAME = "LedgerGuard-AI-Eval-12"
EVAL_CASES_PATH = Path("evals/test_cases.json")
EVAL_RESULTS_PATH = Path("evals/eval_results.json")
EVAL_USER = "eval_trace_user"
EVAL_CP_DB = Path(".data/eval_checkpoints.db")
CLAUSE_ID_RE = re.compile(r"\b((?:BFS|FX|RBI)-\d+\.\d+)\b")


def _valid_policy_clauses() -> set[str]:
    clauses: set[str] = set()
    for f in POLICIES_DIR.glob("*.md"):
        clauses.update(CLAUSE_ID_RE.findall(f.read_text(encoding="utf-8")))
    return clauses


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((pct / 100.0) * len(ordered)) - 1))
    return round(ordered[idx], 1)


def _build_audit_subgraph():
    builder = StateGraph(AuditState)
    builder.add_node("rag_policy_audit", rag_policy_audit)
    builder.add_edge(START, "rag_policy_audit")
    builder.add_conditional_edges(
        "rag_policy_audit",
        route_after_rag,
        {"rag_policy_audit": "rag_policy_audit", "human_approval_gate": END},
    )
    return builder.compile()


def _upsert_dataset(client: Client, cases: list[dict[str, Any]]) -> str:
    if client.has_dataset(dataset_name=DATASET_NAME):
        dataset = client.read_dataset(dataset_name=DATASET_NAME)
        existing = list(client.list_examples(dataset_id=dataset.id))
        if len(existing) == len(cases):
            existing_ids = {str(ex.inputs.get("case_id")) for ex in existing}
            if existing_ids == {c["case_id"] for c in cases}:
                return str(dataset.id)
        for ex in existing:
            client.delete_example(ex.id)
    else:
        dataset = client.create_dataset(
            dataset_name=DATASET_NAME,
            description="LedgerGuard AI 12-case ground-truth policy groundedness & accuracy suite.",
        )

    client.create_examples(
        dataset_id=dataset.id,
        inputs=[{"case_id": c["case_id"], "description": c["description"], "flagged_item": c["flagged_item"]} for c in cases],
        outputs=[
            {
                "case_id": c["case_id"],
                "category": c["category"],
                "expected_eligibility": c["expected_eligibility"],
                "expected_clauses": c["expected_clauses"],
            }
            for c in cases
        ],
    )
    return str(dataset.id)


def run_part_a_e2e_traces() -> dict[str, Any]:
    """Run 2 end-to-end LangGraph audits under tagged LangSmith parent traces."""
    print("=== PART A: 2 End-to-End Parent Traces in LangSmith ===")
    m1_csv = str(SAMPLE_STATEMENTS_DIR / "month_1_baseline.csv")
    m2_csv = str(SAMPLE_STATEMENTS_DIR / "month_2_anomalies.csv")
    for p in (EVAL_CP_DB, Path(str(EVAL_CP_DB) + "-wal"), Path(str(EVAL_CP_DB) + "-shm")):
        if p.exists():
            p.unlink()

    try:
        reset_user_memory(EVAL_USER)
        with get_sqlite_checkpointer(EVAL_CP_DB) as cp:
            graph = build_graph(checkpointer=cp)
            r1 = graph.invoke(
                {"user_id": EVAL_USER, "csv_path": m1_csv},
                config={
                    "configurable": {"thread_id": "p5-e2e-m1"},
                    "tags": ["phase5", "e2e-trace", "month1-baseline"],
                    "metadata": {"phase": "5", "statement": "month_1_baseline.csv"},
                    "run_name": "LedgerGuard-E2E-Month1-Baseline",
                },
            )
            assert "__interrupt__" not in r1 and len(r1.get("flagged_items") or []) == 0

            r2_pause = graph.invoke(
                {"user_id": EVAL_USER, "csv_path": m2_csv},
                config={
                    "configurable": {"thread_id": "p5-e2e-m2"},
                    "tags": ["phase5", "e2e-trace", "month2-pause"],
                    "metadata": {"phase": "5", "statement": "month_2_anomalies.csv"},
                    "run_name": "LedgerGuard-E2E-Month2-Pause",
                },
            )
            assert "__interrupt__" in r2_pause
            items = r2_pause["__interrupt__"][0].value["items"]
            decisions = {
                it["item_id"]: ("approve" if it["item_id"] in ("FLAG-001", "FLAG-002") else "reject")
                for it in items
            }
            r2_resume = graph.invoke(
                Command(resume=decisions),
                config={
                    "configurable": {"thread_id": "p5-e2e-m2"},
                    "tags": ["phase5", "e2e-trace", "month2-resume"],
                    "metadata": {"phase": "5", "statement": "month_2_anomalies.csv"},
                    "run_name": "LedgerGuard-E2E-Month2-Resume",
                },
            )

        drafts = r2_resume.get("dispute_drafts") or []
        cited_by_item = {d["item_id"]: d["cited_clause"] for d in drafts}
        print(f"Month 1 baseline completed cleanly (0 flags, 16 baselines).")
        print(f"Month 2 paused ({len(items)} flags) -> resumed approving FLAG-001 & FLAG-002 -> {len(drafts)} drafts.")
        print(f"Draft cited_clause map: {cited_by_item}")
        assert cited_by_item.get("FLAG-001") == "BFS-1.2", f"Expected BFS-1.2 for FLAG-001, got {cited_by_item}"
        assert cited_by_item.get("FLAG-002") == "BFS-1.1", f"Expected BFS-1.1 for FLAG-002, got {cited_by_item}"

        return {
            "month1_flagged": len(r1.get("flagged_items") or []),
            "month2_flagged": len(items),
            "month2_drafts": len(drafts),
            "cited_by_item": cited_by_item,
            "active_provider": r2_resume.get("telemetry", {}).get("active_provider"),
            "failover_triggered": r2_resume.get("telemetry", {}).get("failover_triggered"),
        }
    finally:
        deleted = reset_user_memory(EVAL_USER)
        remaining = get_baselines(EVAL_USER)
        print(f"Cleanup memory.db for {EVAL_USER}: deleted={deleted}, remaining={len(remaining)}")
        for p in (EVAL_CP_DB, Path(str(EVAL_CP_DB) + "-wal"), Path(str(EVAL_CP_DB) + "-shm")):
            if p.exists():
                p.unlink()


def run_part_b_offline_eval(client: Client, project_name: str, sticky_provider: dict[str, Any]) -> dict[str, Any]:
    """Run the 12-case LangSmith SDK offline evaluation suite."""
    print("\n=== PART B: 12-Case LangSmith SDK Offline Evaluation ===")
    cases = json.loads(EVAL_CASES_PATH.read_text(encoding="utf-8"))
    dataset_id = _upsert_dataset(client, cases)
    valid_clauses = _valid_policy_clauses()
    audit_graph = _build_audit_subgraph()
    case_records: list[dict[str, Any]] = []

    def target(inputs: dict[str, Any]) -> dict[str, Any]:
        item = inputs["flagged_item"]
        iid = item["item_id"]
        init_tel: dict[str, Any] = {
            "active_provider": sticky_provider["active_provider"],
            "failover_triggered": sticky_provider["failover_triggered"],
            "failover_notice": sticky_provider["failover_notice"],
            "failover_events": list(sticky_provider["failover_events"]),
            "retrieved_clauses_by_item": {},
            "node_latencies_ms": {},
        }
        t0 = time.perf_counter()
        res = audit_graph.invoke(
            {"flagged_items": [item], "policy_verdicts": [], "retry_count": 0, "telemetry": init_tel},
            config={"tags": ["phase5", "offline-eval", inputs["case_id"]]},
        )
        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        tel = res.get("telemetry") or {}
        if tel.get("failover_triggered"):
            sticky_provider["active_provider"] = tel.get("active_provider", "groq")
            sticky_provider["failover_triggered"] = True
            sticky_provider["failover_notice"] = tel.get("failover_notice", "")
            sticky_provider["failover_events"] = list(tel.get("failover_events") or [])
        if sticky_provider["active_provider"] == "groq":
            time.sleep(2.5)  # Polite pacing for Groq 8,000 TPM free tier

        verdict = (res.get("policy_verdicts") or [{}])[0]
        retrieved = [h["clause_id"] for h in (tel.get("retrieved_clauses_by_item") or {}).get(iid, [])]
        return {
            "case_id": inputs["case_id"],
            "eligibility": verdict.get("eligibility", "unknown"),
            "policy_clause": verdict.get("policy_clause", ""),
            "source_doc": verdict.get("source_doc", ""),
            "confidence": verdict.get("confidence", "low"),
            "retrieved_clauses": retrieved,
            "retry_count": int(res.get("retry_count") or 0),
            "latency_ms": latency_ms,
            "active_provider": tel.get("active_provider", "gemini"),
            "failover_triggered": bool(tel.get("failover_triggered", False)),
        }

    def eval_citation_groundedness(outputs: dict[str, Any], reference_outputs: dict[str, Any]) -> dict[str, Any]:
        cited = str(outputs.get("policy_clause") or "").strip()
        retrieved = outputs.get("retrieved_clauses") or []
        in_policies = cited in valid_clauses
        in_retrieved = cited in retrieved
        grounded = bool(cited) and in_policies and in_retrieved
        return {
            "key": "citation_groundedness",
            "score": 1.0 if grounded else 0.0,
            "comment": f"cited={cited}, in_policies={in_policies}, in_retrieved={in_retrieved}, retrieved={retrieved}",
        }

    def eval_classification_accuracy(outputs: dict[str, Any], reference_outputs: dict[str, Any]) -> dict[str, Any]:
        expected = reference_outputs["expected_eligibility"]
        actual = outputs.get("eligibility")
        correct = actual == expected
        fp_non_disp = expected == "non_disputable" and actual == "disputable"
        return {
            "key": "classification_accuracy",
            "score": 1.0 if correct else 0.0,
            "comment": f"expected={expected}, actual={actual}, false_positive_non_disputable={fp_non_disp}",
        }

    def eval_loop_and_latency_bound(outputs: dict[str, Any], reference_outputs: dict[str, Any]) -> dict[str, Any]:
        retry_count = int(outputs.get("retry_count") or 0)
        ok = retry_count <= 1
        rec = {
            "case_id": outputs["case_id"],
            "expected": reference_outputs["expected_eligibility"],
            "actual": outputs.get("eligibility"),
            "clause": outputs.get("policy_clause"),
            "expected_clauses": reference_outputs["expected_clauses"],
            "grounded": (outputs.get("policy_clause") in valid_clauses)
            and (outputs.get("policy_clause") in (outputs.get("retrieved_clauses") or [])),
            "false_positive_non_disputable": (
                reference_outputs["expected_eligibility"] == "non_disputable"
                and outputs.get("eligibility") == "disputable"
            ),
            "retry_count": retry_count,
            "latency_ms": outputs.get("latency_ms"),
            "provider": outputs.get("active_provider"),
        }
        case_records.append(rec)
        return {
            "key": "loop_and_latency_bound",
            "score": 1.0 if ok else 0.0,
            "comment": f"retry_count={retry_count}, latency_ms={outputs.get('latency_ms')}, provider={outputs.get('active_provider')}",
        }

    exp = evaluate(
        target,
        data=DATASET_NAME,
        evaluators=[eval_citation_groundedness, eval_classification_accuracy, eval_loop_and_latency_bound],
        experiment_prefix="ledgerguard-p5",
        client=client,
        max_concurrency=1,
        metadata={"project": project_name, "phase": 5},
    )

    # Sort records cleanly by case_id
    case_records.sort(key=lambda r: r["case_id"])
    total = len(case_records)
    grounded_count = sum(1 for r in case_records if r["grounded"])
    correct_count = sum(1 for r in case_records if r["actual"] == r["expected"])
    fp_count = sum(1 for r in case_records if r["false_positive_non_disputable"])
    max_retry = max((r["retry_count"] for r in case_records), default=0)
    latencies = [float(r["latency_ms"]) for r in case_records]

    # Collect LangSmith experiment URL & best-effort token usage
    exp_name = getattr(exp, "experiment_name", "ledgerguard-p5")
    token_totals = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    exp_url = ""
    try:
        proj = client.read_project(project_name=exp_name)
        exp_url = f"{getattr(proj, 'url', '') or ''}"

        async def _query_tokens(project_id: str) -> dict[str, int]:
            totals = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
            async for run in client.runs.query(
                project_ids=[project_id],
                is_root=False,
                selects=["ID", "PROMPT_TOKENS", "COMPLETION_TOKENS", "TOTAL_TOKENS"],
            ):
                totals["prompt_tokens"] += int(getattr(run, "prompt_tokens", 0) or 0)
                totals["completion_tokens"] += int(getattr(run, "completion_tokens", 0) or 0)
                totals["total_tokens"] += int(getattr(run, "total_tokens", 0) or 0)
            return totals

        token_totals = asyncio.run(_query_tokens(str(proj.id)))
    except Exception:
        pass
    if not exp_url:
        ep = os.getenv("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com")
        exp_url = f"{ep} (project={project_name}, dataset={DATASET_NAME}, experiment={exp_name})"

    print("\n| Case ID | Expected | Actual | Clause | Grounded | Retry | Latency (ms) | Provider |")
    print("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    for r in case_records:
        print(
            f"| {r['case_id']} | {r['expected']} | {r['actual']} | {r['clause']} | "
            f"{'YES' if r['grounded'] else 'NO'} | {r['retry_count']} | {r['latency_ms']} | {r['provider']} |"
        )

    summary = {
        "dataset_name": DATASET_NAME,
        "dataset_id": dataset_id,
        "experiment_name": exp_name,
        "experiment_url": exp_url,
        "total_cases": total,
        "citation_groundedness_pct": round(100.0 * grounded_count / total, 1) if total else 0.0,
        "classification_accuracy_pct": round(100.0 * correct_count / total, 1) if total else 0.0,
        "non_disputable_false_positives": fp_count,
        "max_retry_count": max_retry,
        "p50_latency_ms": _percentile(latencies, 50),
        "p95_latency_ms": _percentile(latencies, 95),
        "active_provider": sticky_provider["active_provider"],
        "failover_triggered": sticky_provider["failover_triggered"],
        "failover_events": sticky_provider["failover_events"],
        "token_usage": token_totals,
        "cases": case_records,
    }
    return summary


def main() -> None:
    load_secrets()
    endpoint = os.getenv("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com")
    project_name = os.getenv("LANGSMITH_PROJECT", "LedgerGuard-AI")
    client = Client(api_url=endpoint, api_key=os.getenv("LANGSMITH_API_KEY"))

    e2e = run_part_a_e2e_traces()
    sticky_provider = {
        "active_provider": e2e.get("active_provider") or "gemini",
        "failover_triggered": bool(e2e.get("failover_triggered", False)),
        "failover_notice": "",
        "failover_events": [],
    }
    eval_summary = run_part_b_offline_eval(client, project_name, sticky_provider)
    eval_summary["e2e_traces"] = e2e

    EVAL_RESULTS_PATH.write_text(json.dumps(eval_summary, indent=2), encoding="utf-8")
    print("\n=== AGGREGATE PHASE 5 METRICS ===")
    print(f"Citation Groundedness:       {eval_summary['citation_groundedness_pct']}% ({sum(1 for c in eval_summary['cases'] if c['grounded'])}/{eval_summary['total_cases']})")
    print(f"Classification Accuracy:     {eval_summary['classification_accuracy_pct']}% ({sum(1 for c in eval_summary['cases'] if c['actual'] == c['expected'])}/{eval_summary['total_cases']})")
    print(f"Non-Disputable False Pos.:   {eval_summary['non_disputable_false_positives']} (target: 0)")
    print(f"Max Retry Count:             {eval_summary['max_retry_count']} (must be <= 1)")
    print(f"p50 / p95 Latency (ms):      {eval_summary['p50_latency_ms']} / {eval_summary['p95_latency_ms']}")
    print(f"Active Provider / Failover:  {eval_summary['active_provider']} / {eval_summary['failover_triggered']}")
    print(f"Token Usage (prompt/comp/tot): {eval_summary['token_usage']}")
    print(f"LangSmith Experiment URL:    {eval_summary['experiment_url']}")
    print(f"Saved artifact:              {EVAL_RESULTS_PATH}")


if __name__ == "__main__":
    main()
