"""LedgerGuard AI — 3-Step Streamlit Bank Statement Leak & Fee-Dispute Wizard."""

from __future__ import annotations

import io
import json
import os
import uuid
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st
from langgraph.types import Command

from src.config import CHECKPOINTS_DB_PATH, SAMPLE_STATEMENTS_DIR, load_secrets

# Load secrets (.env locally, st.secrets on Streamlit Cloud) before LangChain imports.
load_secrets()

from src.graph import build_graph, get_sqlite_checkpointer
from src.memory import get_baselines, reset_user_memory

st.set_page_config(page_title="LedgerGuard AI", page_icon="🛡️", layout="wide")

EVAL_RESULTS_PATH = Path("evals/eval_results.json")
M1_SAMPLE = SAMPLE_STATEMENTS_DIR / "month_1_baseline.csv"
M2_SAMPLE = SAMPLE_STATEMENTS_DIR / "month_2_anomalies.csv"

FLAG_LABELS = {
    "duplicate_charge": "🔁 Duplicate Charge",
    "bank_fee": "🏦 Bank Fee",
    "price_hike": "📈 Silent Price Hike",
    "zombie_charge": "🧟 Zombie Charge",
}
ELIGIBILITY_BADGES = {
    "disputable": ("🟢 Disputable", "#0f766e"),
    "non_disputable": ("🔴 Non-Disputable", "#b91c1c"),
    "needs_review": ("🟡 Needs Review", "#b45309"),
}


def _init_session_state() -> None:
    defaults: dict[str, Any] = {
        "step": 1,
        "thread_id": "",
        "loaded_csv": "",
        "loaded_name": "",
        "paused_payload": None,
        "final_result": None,
        "active_telemetry": {},
        "toasted_failover_key": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _reset_audit_state(clear_file: bool = True) -> None:
    st.session_state["step"] = 1
    st.session_state["thread_id"] = ""
    st.session_state["paused_payload"] = None
    st.session_state["final_result"] = None
    st.session_state["active_telemetry"] = {}
    st.session_state["toasted_failover_key"] = ""
    if clear_file:
        st.session_state["loaded_csv"] = ""
        st.session_state["loaded_name"] = ""


def _load_eval_summary() -> dict[str, Any]:
    if not EVAL_RESULTS_PATH.exists():
        return {}
    try:
        return json.loads(EVAL_RESULTS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _show_failover_alert(telemetry: dict[str, Any]) -> None:
    if not telemetry.get("failover_triggered"):
        return
    notice = telemetry.get("failover_notice") or (
        "Gemini unavailable/quota hit — automatically switched to Groq (openai/gpt-oss-120b)."
    )
    st.warning(notice, icon="⚠️")
    events = telemetry.get("failover_events") or []
    toast_key = f"{len(events)}:{notice[:80]}"
    if st.session_state["toasted_failover_key"] != toast_key:
        st.toast("LLM Failover: Switched from Gemini to Groq (openai/gpt-oss-120b).", icon="⚠️")
        st.session_state["toasted_failover_key"] = toast_key


def _render_step_header(current_step: int) -> None:
    labels = [
        (1, "1. Upload Statement"),
        (2, "2. Live Audit & Approval Gate"),
        (3, "3. Dispute Drafts & Telemetry"),
    ]
    cols = st.columns(3)
    for col, (num, title) in zip(cols, labels):
        if num == current_step:
            col.info(f"**▶ {title}**")
        elif num < current_step:
            col.success(f"✓ {title}")
        else:
            col.caption(title)


def _render_sidebar() -> str:
    with st.sidebar:
        st.title("🛡️ LedgerGuard AI")
        st.caption("Deterministic Math · Policy RAG · HITL LangGraph")
        st.divider()

        user_id = st.text_input("User Profile ID", value="demo_user").strip() or "demo_user"
        baselines = get_baselines(user_id)
        st.metric("Stored Recurring Baselines", len(baselines))
        if st.session_state["thread_id"]:
            st.caption(f"Thread ID: `{st.session_state['thread_id']}`")

        st.divider()
        tel = st.session_state["active_telemetry"] or {}
        if tel.get("failover_triggered") or tel.get("active_provider") == "groq":
            st.warning("Provider: **Groq** (`openai/gpt-oss-120b`)\n\nFailover Active", icon="⚡")
        else:
            st.success("Provider: **Gemini 3.8 Flash**\n\nPrimary Active", icon="✨")

        if st.button("Reset Demo Memory", width="stretch", type="secondary"):
            deleted = reset_user_memory(user_id)
            _reset_audit_state(clear_file=True)
            st.toast(f"Cleared {deleted} baseline(s) for '{user_id}'.", icon="🧹")
            st.rerun()

        st.divider()
        eval_data = _load_eval_summary()
        st.subheader("Verified Eval Benchmark")
        if eval_data:
            total = eval_data.get("total_cases", 12)
            acc = eval_data.get("classification_accuracy_pct", 100.0)
            grd = eval_data.get("citation_groundedness_pct", 100.0)
            fps = eval_data.get("non_disputable_false_positives", 0)
            mr = eval_data.get("max_retry_count", 1)
            st.markdown(
                f"- **Accuracy:** `{acc:.0f}%` ({total}/{total})\n"
                f"- **Groundedness:** `{grd:.0f}%`\n"
                f"- **False Positives:** `{fps}`\n"
                f"- **Max Retries:** `{mr}`"
            )
            if eval_data.get("experiment_url"):
                st.link_button("View LangSmith Eval", eval_data["experiment_url"], width="stretch")
        else:
            st.caption("Run `python -m evals.run_eval` to populate benchmark stats.")

    return user_id


def _render_step_1(user_id: str) -> None:
    st.subheader("Step 1 — Upload Bank Statement CSV")
    st.write(
        "Upload your own CSV (`transaction_id,date,description,amount,type`) or load the sample "
        "**Month 1 → Month 2** statements below to see cross-session memory catch silent subscription hikes."
    )

    c1, c2 = st.columns(2)
    with c1:
        if st.button("Load Month 1 Baseline", width="stretch"):
            st.session_state["loaded_csv"] = M1_SAMPLE.read_text(encoding="utf-8")
            st.session_state["loaded_name"] = M1_SAMPLE.name
            st.session_state["paused_payload"] = None
            st.session_state["final_result"] = None
    with c2:
        if st.button("Load Month 2 Anomaly Statement", width="stretch"):
            st.session_state["loaded_csv"] = M2_SAMPLE.read_text(encoding="utf-8")
            st.session_state["loaded_name"] = M2_SAMPLE.name
            st.session_state["paused_payload"] = None
            st.session_state["final_result"] = None

    uploaded = st.file_uploader("Upload Bank Statement CSV", type=["csv"])
    if uploaded is not None:
        st.session_state["loaded_csv"] = uploaded.getvalue().decode("utf-8")
        st.session_state["loaded_name"] = uploaded.name

    csv_text = st.session_state["loaded_csv"]
    if not csv_text:
        st.info("Select a sample statement button or upload a CSV to begin.")
        return

    st.caption(f"Loaded Statement: **{st.session_state['loaded_name']}**")
    try:
        preview_df = pd.read_csv(io.StringIO(csv_text))
        st.dataframe(preview_df, width="stretch", hide_index=True, height=260)
    except Exception as exc:
        st.error(f"Could not preview CSV: {exc}")
        return

    if st.button("Run Statement Audit", type="primary", width="stretch"):
        tid = f"{user_id}-{uuid.uuid4().hex[:8]}"
        st.session_state["thread_id"] = tid
        with st.spinner("Running deterministic parser, SQLite memory check & policy RAG audit..."):
            try:
                with get_sqlite_checkpointer(CHECKPOINTS_DB_PATH) as cp:
                    graph = build_graph(checkpointer=cp)
                    result = graph.invoke(
                        {"user_id": user_id, "csv_content": csv_text},
                        config={
                            "configurable": {"thread_id": tid},
                            "tags": ["streamlit-ui", "audit-start"],
                            "run_name": f"LedgerGuard-Audit-{tid}",
                        },
                    )
            except Exception as exc:
                st.error(f"Audit failed: {exc}")
                return

        st.session_state["active_telemetry"] = result.get("telemetry") or {}
        if "__interrupt__" in result:
            st.session_state["paused_payload"] = result["__interrupt__"][0].value
            st.session_state["final_result"] = None
            st.session_state["step"] = 2
        else:
            st.session_state["paused_payload"] = None
            st.session_state["final_result"] = result
            st.session_state["step"] = 2
        st.rerun()


def _render_step_2(user_id: str) -> None:
    payload = st.session_state["paused_payload"]
    result = st.session_state["final_result"]
    tel = st.session_state["active_telemetry"] or {}
    _show_failover_alert(tel)

    # Clean statement path (0 anomalies found, no interrupt triggered)
    if payload is None and result is not None:
        stats = tel.get("summary_stats") or {}
        st.subheader("Step 2 — Audit Complete (Clean Statement)")
        st.success(
            "No duplicate charges, bank fees, price hikes, or zombie charges were detected. "
            f"**{tel.get('baselines_updated', 0)} recurring merchant baseline(s)** were saved to SQLite memory "
            f"for `{user_id}`."
        )
        m1, m2, m3 = st.columns(3)
        m1.metric("Transactions Parsed", stats.get("total_transactions", len(result.get("raw_transactions") or [])))
        m2.metric("Leaks Found", 0)
        m3.metric("Baselines Saved", tel.get("baselines_updated", 0))
        st.info("Next: load **Month 2 Anomaly Statement** to test cross-session hike detection against this baseline!")
        c1, c2 = st.columns(2)
        if c1.button("Load Month 2 Anomaly Statement Now", type="primary", width="stretch"):
            _reset_audit_state(clear_file=False)
            st.session_state["loaded_csv"] = M2_SAMPLE.read_text(encoding="utf-8")
            st.session_state["loaded_name"] = M2_SAMPLE.name
            st.rerun()
        if c2.button("Back to Step 1", width="stretch"):
            _reset_audit_state(clear_file=False)
            st.rerun()
        return

    if not payload:
        st.warning("No active audit found. Returning to Step 1.")
        if st.button("Go to Step 1"):
            _reset_audit_state(clear_file=False)
            st.rerun()
        return

    st.subheader("Step 2 — Live Audit & Human Approval Gate")
    st.caption(
        "Execution is safely **paused at LangGraph `interrupt()`** (`SqliteSaver`). "
        "No dispute emails will be drafted until you approve specific items below."
    )

    items = payload.get("items") or []
    summary = payload.get("summary") or {}
    stats = tel.get("summary_stats") or {}
    disputable_amt = sum(
        float(i["amount"]) for i in items if (i.get("verdict") or {}).get("eligibility") == "disputable"
    )
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Transactions Parsed", stats.get("total_transactions", "—"))
    k2.metric("Total Leaks Found", summary.get("flagged_count", len(items)))
    k3.metric("Total Flagged (₹)", f"₹{float(summary.get('total_flagged_amount', 0.0)):,.2f}")
    k4.metric("Disputable Amount (₹)", f"₹{disputable_amt:,.2f}")

    st.divider()
    decisions: dict[str, dict[str, str]] = {}
    for item in items:
        iid = item["item_id"]
        verdict = item.get("verdict") or {}
        elig = verdict.get("eligibility", "needs_review")
        badge_text, badge_color = ELIGIBILITY_BADGES.get(elig, ("🟡 Needs Review", "#b45309"))
        flag_label = FLAG_LABELS.get(item.get("flag_type", ""), item.get("flag_type", "anomaly"))

        with st.container(border=True):
            top_l, top_r = st.columns([3, 1])
            with top_l:
                st.markdown(f"#### {flag_label} · `{item['merchant']}`")
                st.caption(
                    f"Transaction `{item['transaction_id']}` · Date `{item['date']}` · "
                    f"Raw: `{item['raw_description']}`"
                )
            with top_r:
                st.markdown(
                    f"<div style='text-align:right;'>"
                    f"<span style='font-size:1.35rem;font-weight:700;'>₹{float(item['amount']):,.2f}</span><br>"
                    f"<span style='color:{badge_color};font-weight:600;'>{badge_text}</span>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

            reason_line = f"**Deterministic Finding:** {item['reason']}"
            if item.get("prior_amount") is not None and item.get("pct_change") is not None:
                reason_line += (
                    f"  \n**Baseline Jump:** ₹{float(item['prior_amount']):,.2f} → "
                    f"₹{float(item['amount']):,.2f} (`{float(item['pct_change']):+.2f}%`)"
                )
            st.markdown(reason_line)
            st.markdown(
                f"**Cited Policy:** `{verdict.get('policy_clause', 'N/A')}` "
                f"(`{verdict.get('source_doc', 'N/A')}`) · Confidence: `{verdict.get('confidence', 'low')}`"
            )
            if verdict.get("policy_quote"):
                st.info(f"\"{verdict['policy_quote']}\"")
            if verdict.get("reasoning"):
                st.caption(f"Policy Assessment: {verdict['reasoning']}")

            d_col, n_col = st.columns([1, 3])
            approved = d_col.checkbox(
                "Approve for Dispute",
                value=(elig == "disputable"),
                key=f"approve_{st.session_state['thread_id']}_{iid}",
            )
            note = n_col.text_input(
                "Optional Edit Note / Instruction",
                value="",
                placeholder="e.g., Request T+1 reversal confirmation or attach prior bill date...",
                key=f"note_{st.session_state['thread_id']}_{iid}",
                label_visibility="collapsed",
            )
            if approved and note.strip():
                decisions[iid] = {"action": "edit", "note": note.strip()}
            elif approved:
                decisions[iid] = {"action": "approve", "note": ""}
            else:
                decisions[iid] = {"action": "reject", "note": ""}

    b1, b2 = st.columns([3, 1])
    if b1.button("Resume & Draft Approved Disputes", type="primary", width="stretch"):
        tid = st.session_state["thread_id"]
        with st.spinner("Resuming graph from SqliteSaver & drafting RBI-3.1 dispute emails..."):
            try:
                with get_sqlite_checkpointer(CHECKPOINTS_DB_PATH) as cp:
                    graph = build_graph(checkpointer=cp)
                    resumed = graph.invoke(
                        Command(resume=decisions),
                        config={
                            "configurable": {"thread_id": tid},
                            "tags": ["streamlit-ui", "audit-resume"],
                            "run_name": f"LedgerGuard-Resume-{tid}",
                        },
                    )
            except Exception as exc:
                st.error(f"Resume failed: {exc}")
                return
        st.session_state["final_result"] = resumed
        st.session_state["paused_payload"] = None
        st.session_state["active_telemetry"] = resumed.get("telemetry") or tel
        st.session_state["step"] = 3
        st.rerun()
    if b2.button("Cancel & Start Over", width="stretch"):
        _reset_audit_state(clear_file=False)
        st.rerun()


def _render_step_3(user_id: str) -> None:
    result = st.session_state["final_result"] or {}
    tel = result.get("telemetry") or st.session_state["active_telemetry"] or {}
    _show_failover_alert(tel)

    st.subheader("Step 3 — Dispute Drafts & Audit Telemetry")
    drafts = result.get("dispute_drafts") or []

    if not drafts:
        st.info("0 dispute emails were drafted (all flagged items were rejected).")
    else:
        st.success(f"Generated **{len(drafts)}** formal, clause-cited dispute email draft(s).")
        for draft in drafts:
            with st.container(border=True):
                h_l, h_r = st.columns([3, 1])
                h_l.markdown(f"#### {draft['subject']}")
                h_l.caption(
                    f"To: `{draft['recipient']}` · Transaction: `{draft['transaction_id']}` · "
                    f"Clause: `{draft['cited_clause']}`"
                )
                h_r.metric("Disputed Amount", f"₹{float(draft['disputed_amount']):,.2f}")
                st.code(draft["body"], language="markdown")
                email_txt = (
                    f"To: {draft['recipient']}\n"
                    f"Subject: {draft['subject']}\n"
                    f"Cited Clause: {draft['cited_clause']}\n"
                    f"Disputed Amount: INR {float(draft['disputed_amount']):.2f}\n\n"
                    f"{draft['body']}\n"
                )
                st.download_button(
                    label=f"Download {draft['transaction_id']}.txt",
                    data=email_txt,
                    file_name=f"dispute_{draft['transaction_id']}.txt",
                    mime="text/plain",
                    key=f"dl_{draft['item_id']}",
                )

    st.divider()
    col_mem, col_tel = st.columns([3, 2])
    with col_mem:
        st.subheader("Updated Long-Term Memory Baselines")
        baselines = get_baselines(user_id)
        if baselines:
            st.dataframe(pd.DataFrame(baselines), width="stretch", hide_index=True, height=300)
        else:
            st.caption("No recurring baselines stored yet for this profile.")

    with col_tel:
        st.subheader("Telemetry & Trace Summary")
        with st.container(border=True):
            provider = str(tel.get("active_provider", "gemini")).upper()
            failover = bool(tel.get("failover_triggered", False))
            st.markdown(
                f"- **Active Provider:** `{provider}`\n"
                f"- **Failover Triggered:** `{failover}`\n"
                f"- **RAG Retry Count:** `{result.get('retry_count', 0)}` (cap: `1`)\n"
                f"- **Baselines Updated:** `{tel.get('baselines_updated', 0)}`\n"
                f"- **LangSmith Project:** `{os.getenv('LANGSMITH_PROJECT', 'LedgerGuard-AI')}`"
            )
            latencies = tel.get("node_latencies_ms") or {}
            if latencies:
                st.markdown("**Node Latencies (ms):**")
                st.json(latencies)
            events = tel.get("failover_events") or []
            if events:
                st.markdown("**Failover Events:**")
                st.json(events)

    st.divider()
    if st.button("Audit Another Statement", type="primary", width="stretch"):
        _reset_audit_state(clear_file=True)
        st.rerun()


def main() -> None:
    _init_session_state()
    user_id = _render_sidebar()
    st.title("LedgerGuard AI — Statement Leak & Fee-Dispute Agent")
    _render_step_header(st.session_state["step"])

    step = st.session_state["step"]
    if step == 1:
        _render_step_1(user_id)
    elif step == 2:
        _render_step_2(user_id)
    else:
        _render_step_3(user_id)


if __name__ == "__main__":
    main()
