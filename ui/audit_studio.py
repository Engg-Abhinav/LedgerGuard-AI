"""Statement Audit Studio — Interactive 3-Step HITL LangGraph Wizard."""

from __future__ import annotations

import html
import io
import uuid

import pandas as pd
import streamlit as st
from langgraph.types import Command

from src.config import CHECKPOINTS_DB_PATH, SAMPLE_STATEMENTS_DIR
from src.graph import build_graph, get_sqlite_checkpointer
from src.memory import log_audit_run, reset_user_memory
from ui.theme import (
    ELIGIBILITY_META,
    FLAG_META,
    get_page,
    pill,
    render_kpi_card,
    render_page_header,
    render_step_bar,
    reset_audit_state,
)

M1_SAMPLE = SAMPLE_STATEMENTS_DIR / "month_1_baseline.csv"
M2_SAMPLE = SAMPLE_STATEMENTS_DIR / "month_2_anomalies.csv"


def _render_step_1(user_id: str) -> None:
    st.markdown('<div class="lg-divider-label">Step 1 · Select or Upload Statement</div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.write(
            "Upload a bank statement CSV (`transaction_id,date,description,amount,type`) or use our "
            "**Month 1 → Month 2** sample statements to test cross-session memory in 30 seconds."
        )
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Load Month 1 Baseline", width="stretch", key="studio_load_m1"):
                st.session_state["loaded_csv"] = M1_SAMPLE.read_text(encoding="utf-8")
                st.session_state["loaded_name"] = M1_SAMPLE.name
                st.session_state["paused_payload"] = None
                st.session_state["final_result"] = None
        with c2:
            if st.button("Load Month 2 Anomaly Statement", width="stretch", key="studio_load_m2"):
                st.session_state["loaded_csv"] = M2_SAMPLE.read_text(encoding="utf-8")
                st.session_state["loaded_name"] = M2_SAMPLE.name
                st.session_state["paused_payload"] = None
                st.session_state["final_result"] = None

        uploaded = st.file_uploader("Upload Bank Statement CSV", type=["csv"], key="studio_csv_uploader")
        if uploaded is not None:
            st.session_state["loaded_csv"] = uploaded.getvalue().decode("utf-8")
            st.session_state["loaded_name"] = uploaded.name

    csv_text = st.session_state.get("loaded_csv", "")
    if not csv_text:
        st.info("Click a sample statement button above or upload a CSV file to preview and audit.")
        return

    try:
        preview_df = pd.read_csv(io.StringIO(csv_text))
    except Exception as exc:
        st.error(f"Could not parse CSV preview: {exc}")
        return

    total_rows = len(preview_df)
    total_debits = 0.0
    total_credits = 0.0
    if {"amount", "type"}.issubset(set(c.lower().strip() for c in preview_df.columns)):
        norm_cols = {c.lower().strip(): c for c in preview_df.columns}
        amt_series = pd.to_numeric(preview_df[norm_cols["amount"]], errors="coerce").fillna(0.0)
        typ_series = preview_df[norm_cols["type"]].astype(str).str.upper().str.strip()
        total_debits = float(amt_series[typ_series == "DEBIT"].sum())
        total_credits = float(amt_series[typ_series == "CREDIT"].sum())

    m1, m2, m3 = st.columns(3)
    with m1:
        render_kpi_card("Statement Rows", f"{total_rows}", st.session_state.get("loaded_name", "uploaded.csv"))
    with m2:
        render_kpi_card("Total Debits (₹)", f"₹{total_debits:,.2f}", "Outgoing transactions")
    with m3:
        render_kpi_card("Total Credits (₹)", f"₹{total_credits:,.2f}", "Incoming deposits")

    st.markdown('<div class="lg-divider-label">Transaction Preview</div>', unsafe_allow_html=True)
    st.dataframe(preview_df, width="stretch", hide_index=True, height=270)

    if st.button("Run Statement Audit", type="primary", width="stretch", key="studio_run_audit"):
        tid = f"{user_id}-{uuid.uuid4().hex[:8]}"
        st.session_state["thread_id"] = tid
        with st.spinner("Running Pandas detector, SQLite memory check & 768d FAISS policy audit..."):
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
                st.error(f"Audit execution failed: {exc}")
                return

        st.session_state["active_telemetry"] = result.get("telemetry") or {}
        if "__interrupt__" in result:
            st.session_state["paused_payload"] = result["__interrupt__"][0].value
            st.session_state["final_result"] = None
        else:
            st.session_state["paused_payload"] = None
            st.session_state["final_result"] = result
            tel_done = result.get("telemetry") or {}
            stats_done = tel_done.get("summary_stats") or {}
            log_audit_run(
                user_id=user_id,
                statement_name=st.session_state.get("loaded_name") or "uploaded.csv",
                rows_parsed=int(stats_done.get("total_transactions", len(result.get("raw_transactions") or []))),
                leaks_found=0,
                disputable_amount=0.0,
                drafts_generated=0,
                active_provider=str(tel_done.get("active_provider", "gemini")),
            )
        st.session_state["step"] = 2
        st.rerun()


def _render_step_2(user_id: str) -> None:
    payload = st.session_state.get("paused_payload")
    result = st.session_state.get("final_result")
    tel = st.session_state.get("active_telemetry") or {}

    # Clean statement fast path (0 anomalies found, no HITL interrupt needed)
    if payload is None and result is not None:
        stats = tel.get("summary_stats") or {}
        saved_count = int(tel.get("baselines_updated", 0))
        with st.container(border=True):
            st.markdown(
                f'{pill("Clean Statement", "emerald")} {pill("0 Leaks Detected", "cyan")}',
                unsafe_allow_html=True,
            )
            st.markdown("### Zero anomalies detected — baseline saved to SQLite memory")
            st.write(
                f"All **{stats.get('total_transactions', len(result.get('raw_transactions') or []))}** transactions "
                f"passed deterministic duplicate/fee checks and historical memory recall. "
                f"**{saved_count} recurring merchant baseline(s)** are now stored for `{user_id}`."
            )

        k1, k2, k3 = st.columns(3)
        with k1:
            render_kpi_card("Transactions Parsed", str(stats.get("total_transactions", 0)), "Deterministic Pandas pass")
        with k2:
            render_kpi_card("Leaks Flagged", "0", "Clean baseline statement")
        with k3:
            render_kpi_card("Baselines Saved", str(saved_count), f"Stored for '{user_id}'")

        st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
        b1, b2, b3 = st.columns([2.2, 1.35, 0.85])
        with b1:
            if st.button("Load Month 2 & Test Memory →", type="primary", width="stretch", key="studio_next_m2"):
                reset_audit_state(clear_file=False)
                st.session_state["loaded_csv"] = M2_SAMPLE.read_text(encoding="utf-8")
                st.session_state["loaded_name"] = M2_SAMPLE.name
                st.rerun()
        with b2:
            if st.button("Memory Vault →", type="secondary", width="stretch", key="studio_to_vault"):
                st.switch_page(get_page("memory"))
        with b3:
            if st.button("Back", type="secondary", width="stretch", key="studio_clean_back"):
                reset_audit_state(clear_file=False)
                st.rerun()
        return

    if not payload:
        st.warning("No active audit run found in this session.")
        if st.button("Return to Step 1", type="primary", key="studio_missing_back"):
            reset_audit_state(clear_file=False)
            st.rerun()
        return

    st.markdown('<div class="lg-divider-label">Step 2 · Human-in-the-Loop Approval Gate (interrupt)</div>', unsafe_allow_html=True)
    st.caption(
        "Graph execution is safely **paused at LangGraph `interrupt()`** backed by `SqliteSaver`. "
        "Zero dispute emails are drafted until you explicitly approve items below."
    )

    items = payload.get("items") or []
    summary = payload.get("summary") or {}
    stats = tel.get("summary_stats") or {}
    disputable_amt = sum(
        float(i["amount"]) for i in items if (i.get("verdict") or {}).get("eligibility") == "disputable"
    )

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Transactions Parsed", str(stats.get("total_transactions", "—")), "Pandas deterministic engine")
    with k2:
        render_kpi_card("Leaks Flagged", str(summary.get("flagged_count", len(items))), "Rules + SQLite recall")
    with k3:
        render_kpi_card("Total Flagged (₹)", f"₹{float(summary.get('total_flagged_amount', 0.0)):,.2f}", "Combined anomaly exposure")
    with k4:
        render_kpi_card("Disputable Amount (₹)", f"₹{disputable_amt:,.2f}", "Policy-eligible recoveries")

    st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
    decisions: dict[str, dict[str, str]] = {}
    for item in items:
        iid = item["item_id"]
        verdict = item.get("verdict") or {}
        elig = verdict.get("eligibility", "needs_review")
        elig_label, elig_variant = ELIGIBILITY_META.get(elig, ("Needs Review", "amber"))
        flag_label, flag_variant = FLAG_META.get(item.get("flag_type", ""), (item.get("flag_type", "Anomaly"), "slate"))
        clause_id = verdict.get("policy_clause", "N/A")
        source_doc = verdict.get("source_doc", "N/A")
        conf = verdict.get("confidence", "low")

        with st.container(border=True):
            l_col, r_col = st.columns([3.2, 1.2])
            with l_col:
                st.markdown(
                    f'{pill(flag_label, flag_variant)} {pill(elig_label, elig_variant)} '
                    f'{pill(f"Clause {clause_id}", "indigo")} {pill(f"Conf: {conf}", "slate")}',
                    unsafe_allow_html=True,
                )
                st.markdown(f"#### {item['merchant']}")
                st.caption(
                    f"Transaction `{item['transaction_id']}` · Date `{item['date']}` · "
                    f"Raw narration: `{item['raw_description']}`"
                )
            with r_col:
                st.markdown(
                    f'<div style="text-align:right;padding-top:0.35rem;">'
                    f'<div style="font-size:1.45rem;font-weight:800;color:#F8FAFC;">₹{float(item["amount"]):,.2f}</div>'
                    f'<div style="font-size:0.74rem;color:#94A3B8;">Source: {html.escape(source_doc)}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

            st.markdown(f"**Finding:** {item['reason']}")
            if item.get("prior_amount") is not None and item.get("pct_change") is not None:
                st.markdown(
                    f"**Baseline Delta:** ₹{float(item['prior_amount']):,.2f} → "
                    f"₹{float(item['amount']):,.2f} (`{float(item['pct_change']):+.2f}%`)"
                )

            if verdict.get("policy_quote") or verdict.get("reasoning"):
                with st.expander(f"View cited policy clause & quote ({clause_id})"):
                    if verdict.get("policy_quote"):
                        st.markdown(
                            f'<div class="lg-quote">“{html.escape(str(verdict["policy_quote"]))}”</div>',
                            unsafe_allow_html=True,
                        )
                    if verdict.get("reasoning"):
                        st.caption(f"Policy Assessment: {verdict['reasoning']}")

            d_col, n_col = st.columns([1.25, 2.75])
            approved = d_col.checkbox(
                "Approve for Dispute",
                value=(elig == "disputable"),
                key=f"approve_{st.session_state['thread_id']}_{iid}",
            )
            note = n_col.text_input(
                "Optional Edit Note",
                value="",
                placeholder="Optional note to include in dispute email (marks action as 'edit')...",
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
    with b1:
        if st.button("Resume & Draft Approved Disputes", type="primary", width="stretch", key="studio_resume_btn"):
            tid = st.session_state["thread_id"]
            with st.spinner("Resuming SqliteSaver checkpoint & drafting clause-cited RBI-3.1 emails..."):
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
            res_tel = resumed.get("telemetry") or tel
            st.session_state["active_telemetry"] = res_tel
            res_stats = res_tel.get("summary_stats") or {}
            res_drafts = resumed.get("dispute_drafts") or []
            log_audit_run(
                user_id=user_id,
                statement_name=st.session_state.get("loaded_name") or "uploaded.csv",
                rows_parsed=int(res_stats.get("total_transactions", len(resumed.get("raw_transactions") or []))),
                leaks_found=len(items),
                disputable_amount=float(disputable_amt),
                drafts_generated=len(res_drafts),
                active_provider=str(res_tel.get("active_provider", "gemini")),
            )
            st.session_state["step"] = 3
            st.rerun()
    with b2:
        if st.button("Cancel & Start Over", type="secondary", width="stretch", key="studio_cancel_btn"):
            reset_audit_state(clear_file=False)
            st.rerun()


def _render_step_3(user_id: str) -> None:
    result = st.session_state.get("final_result") or {}
    tel = result.get("telemetry") or st.session_state.get("active_telemetry") or {}

    st.markdown('<div class="lg-divider-label">Step 3 · Formal Dispute Drafts & Export</div>', unsafe_allow_html=True)
    drafts = result.get("dispute_drafts") or []

    if not drafts:
        st.info("0 dispute emails were drafted because all flagged items were rejected.")
    else:
        total_disputed = sum(float(d["disputed_amount"]) for d in drafts)
        k1, k2, k3 = st.columns(3)
        with k1:
            render_kpi_card("Drafts Generated", str(len(drafts)), "RBI-3.1 compliant emails")
        with k2:
            render_kpi_card("Total Disputed (₹)", f"₹{total_disputed:,.2f}", "Ready to send")
        with k3:
            render_kpi_card("Baselines Updated", str(tel.get("baselines_updated", 0)), f"Profile: {user_id}")

        bundle_parts: list[str] = []
        for draft in drafts:
            email_txt = (
                f"To: {draft['recipient']}\n"
                f"Subject: {draft['subject']}\n"
                f"Transaction ID: {draft['transaction_id']}\n"
                f"Cited Clause: {draft['cited_clause']}\n"
                f"Disputed Amount: INR {float(draft['disputed_amount']):.2f}\n\n"
                f"{draft['body']}\n"
            )
            bundle_parts.append(email_txt)

            with st.container(border=True):
                h_l, h_r = st.columns([3.2, 1.2])
                with h_l:
                    clause_badge = f"Clause {draft['cited_clause']}"
                    st.markdown(
                        f"{pill(clause_badge, 'emerald')} "
                        f"{pill(draft['transaction_id'], 'slate')}",
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"#### {draft['subject']}")
                    st.caption(f"Recipient: `{draft['recipient']}`")
                with h_r:
                    st.markdown(
                        f'<div style="text-align:right;padding-top:0.35rem;">'
                        f'<div style="font-size:1.38rem;font-weight:800;color:#6EE7B7;">₹{float(draft["disputed_amount"]):,.2f}</div>'
                        f'<div style="font-size:0.72rem;color:#94A3B8;">Disputed Amount</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                st.code(draft["body"], language="markdown")
                st.download_button(
                    label=f"Download {draft['transaction_id']}.txt",
                    data=email_txt,
                    file_name=f"dispute_{draft['transaction_id']}.txt",
                    mime="text/plain",
                    key=f"dl_{draft['item_id']}",
                )

        bundle_text = ("\n" + "=" * 72 + "\n\n").join(bundle_parts)
        st.download_button(
            label="Download All Drafts (.txt)",
            data=bundle_text,
            file_name=f"ledgerguard_disputes_{st.session_state.get('thread_id', user_id)}.txt",
            mime="text/plain",
            type="primary",
            width="stretch",
            key="dl_all_bundle",
        )

    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
    n1, n2, n3, n4 = st.columns(4)
    with n1:
        if st.button("View Updated Baselines →", type="secondary", width="stretch", key="s3_to_memory"):
            st.switch_page(get_page("memory"))
    with n2:
        if st.button("Inspect Run Telemetry →", type="secondary", width="stretch", key="s3_to_telemetry"):
            st.switch_page(get_page("telemetry"))
    with n3:
        if st.button("Reset Demo Memory", type="secondary", width="stretch", key="s3_reset_memory"):
            deleted = reset_user_memory(user_id)
            reset_audit_state(clear_file=True)
            st.toast(f"Cleared {deleted} baseline(s) for '{user_id}'.", icon="🧹")
            st.rerun()
    with n4:
        if st.button("Audit Another Statement", type="primary", width="stretch", key="s3_new_audit"):
            reset_audit_state(clear_file=True)
            st.rerun()


def render() -> None:
    user_id = st.session_state["user_id"]
    render_page_header(
        "Statement Audit Studio",
        "Deterministic Pandas parsing, cross-session SQLite memory, FAISS policy RAG, and persistent HITL approvals.",
        eyebrow="Interactive 3-Step Wizard",
    )
    render_step_bar(st.session_state["step"])

    step = st.session_state["step"]
    if step == 1:
        _render_step_1(user_id)
    elif step == 2:
        _render_step_2(user_id)
    else:
        _render_step_3(user_id)


render()
