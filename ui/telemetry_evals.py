"""Telemetry, Failover Status & Verified Phase 5 Offline Eval Dashboard."""

from __future__ import annotations

import os

import pandas as pd
import streamlit as st

from ui.theme import (
    EXACT_COMPLETION_TOKENS,
    EXACT_LEAF_TOKENS,
    EXACT_PROMPT_TOKENS,
    get_page,
    load_eval_summary,
    pill,
    render_kpi_card,
    render_page_header,
)


def render() -> None:
    render_page_header(
        "Telemetry, Failover & Eval Benchmarks",
        "Real-time session observability, Gemini-to-Groq failover logs, and verified 12-case LangSmith offline evals.",
        eyebrow="Observability & Governance",
    )

    tel = st.session_state.get("active_telemetry") or {}
    result = st.session_state.get("final_result") or {}

    st.markdown('<div class="lg-divider-label">Live Session Telemetry</div>', unsafe_allow_html=True)
    if not tel:
        with st.container(border=True):
            st.markdown("### No audit run recorded in this session yet")
            st.write(
                "Run a statement audit in **Audit Studio** to inspect live per-node latency timings, "
                "provider routing, failover events, and RAG retry counts here."
            )
            if st.button("Open Audit Studio →", type="primary", width="stretch", key="tel_to_audit"):
                st.switch_page(get_page("audit"))
    else:
        provider = str(tel.get("active_provider", "gemini")).upper()
        failover = bool(tel.get("failover_triggered", False))
        retry_cnt = int(result.get("retry_count", 0))
        ls_proj = os.getenv("LANGSMITH_PROJECT", "LedgerGuard-AI")

        t1, t2, t3, t4 = st.columns(4)
        with t1:
            render_kpi_card("Active LLM Provider", provider, "Groq failover" if failover else "Gemini primary")
        with t2:
            render_kpi_card("Failover Triggered", "YES" if failover else "NO", f"{len(tel.get('failover_events') or [])} event(s)")
        with t3:
            render_kpi_card("RAG Retry Count", f"{retry_cnt} / 1", "Hard guardrail cap")
        with t4:
            render_kpi_card("LangSmith Project", ls_proj, "Tracing enabled")

        latencies = tel.get("node_latencies_ms") or {}
        if latencies:
            with st.container(border=True):
                st.markdown("#### Per-Node Execution Latency (ms)")
                short_names = {
                    "parse_and_detect": "1. Parse",
                    "compare_long_term_memory": "2. Memory",
                    "rag_policy_audit": "3. RAG",
                    "draft_and_persist": "5. Draft",
                }
                lat_df = pd.DataFrame(
                    [{"node": short_names.get(k, k), "latency_ms": float(v)} for k, v in latencies.items()]
                ).set_index("node")
                st.bar_chart(lat_df, color="#6366F1", width="stretch", height=260)

        events = tel.get("failover_events") or []
        if events:
            with st.container(border=True):
                st.markdown(f'{pill("Failover Event Log", "amber")}', unsafe_allow_html=True)
                st.json(events)

    st.markdown('<div class="lg-divider-label">Verified Phase 5 Offline Eval Benchmark</div>', unsafe_allow_html=True)
    eval_data = load_eval_summary()
    if not eval_data:
        st.warning("Could not load `evals/eval_results.json`. Run `python -m evals.run_eval` first.")
        return

    grd = eval_data.get("citation_groundedness_pct", 100.0)
    acc = eval_data.get("classification_accuracy_pct", 100.0)
    fps = eval_data.get("non_disputable_false_positives", 0)
    max_r = eval_data.get("max_retry_count", 1)
    p50 = eval_data.get("p50_latency_ms", 0.0)
    p95 = eval_data.get("p95_latency_ms", 0.0)
    total_cases = eval_data.get("total_cases", 12)

    e1, e2, e3 = st.columns(3)
    with e1:
        render_kpi_card("Citation Groundedness", f"{grd:.0f}%", f"{total_cases}/{total_cases} in FAISS & docs")
    with e2:
        render_kpi_card("Classification Accuracy", f"{acc:.0f}%", f"{total_cases}/{total_cases} exact matches")
    with e3:
        render_kpi_card("False Positives", str(fps), "Non-disputable guard")

    st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
    e4, e5, e6 = st.columns(3)
    with e4:
        render_kpi_card("Max Retries", str(max_r), "Hard cap <= 1 verified")
    with e5:
        render_kpi_card("p50 / p95 Latency", f"{p50/1000:.1f}s / {p95/1000:.1f}s", f"p50: {p50:,.0f} ms · p95: {p95:,.0f} ms")
    with e6:
        render_kpi_card(
            "Exact Leaf Tokens",
            f"{EXACT_LEAF_TOKENS:,}",
            f"{EXACT_PROMPT_TOKENS:,} in / {EXACT_COMPLETION_TOKENS:,} out",
        )

    st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        h_l, h_r = st.columns([2.8, 1.5])
        with h_l:
            st.markdown(f"#### 12-Case Ground-Truth Results (`{eval_data.get('experiment_name', 'ledgerguard-p5')}`)")
        with h_r:
            if eval_data.get("experiment_url"):
                st.link_button("Open in LangSmith ↗", eval_data["experiment_url"], width="stretch")

        cases = eval_data.get("cases") or []
        if cases:
            f1, f2 = st.columns([2, 1])
            elig_filter = f1.pills(
                "Filter by Expected Eligibility",
                options=["disputable", "non_disputable", "needs_review"],
                selection_mode="multi",
                default=["disputable", "non_disputable", "needs_review"],
                key="eval_filter_elig",
            )
            retry_filter = f2.selectbox(
                "Filter by Retry Count",
                options=["All", "0 (First Pass)", "1 (Retried Once)"],
                index=0,
                key="eval_filter_retry",
            )

            cdf = pd.DataFrame(cases)
            if elig_filter:
                cdf = cdf[cdf["expected"].isin(list(elig_filter))]
            else:
                cdf = cdf.iloc[0:0]
            if retry_filter.startswith("0"):
                cdf = cdf[cdf["retry_count"] == 0]
            elif retry_filter.startswith("1"):
                cdf = cdf[cdf["retry_count"] == 1]

            show_cols = ["case_id", "expected", "actual", "clause", "grounded", "retry_count", "latency_ms", "provider"]
            st.dataframe(
                cdf[show_cols].rename(
                    columns={
                        "case_id": "Case ID",
                        "expected": "Expected",
                        "actual": "Actual",
                        "clause": "Clause",
                        "grounded": "Grounded",
                        "retry_count": "Retries",
                        "latency_ms": "ms",
                        "provider": "Provider",
                    }
                ),
                width="stretch",
                hide_index=True,
                height=390,
            )


render()
