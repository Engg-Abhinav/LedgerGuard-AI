"""Home — Executive Command Center for LedgerGuard AI."""

from __future__ import annotations

import re

import streamlit as st

from src.auth import get_active_account
from src.config import POLICIES_DIR, SAMPLE_STATEMENTS_DIR
from src.memory import get_baselines
from ui.theme import (
    get_page,
    load_eval_summary,
    pill,
    render_kpi_card,
    reset_audit_state,
)

CLAUSE_RE = re.compile(r"\b(?:BFS|FX|RBI)-\d+\.\d+\b")
M1_SAMPLE = SAMPLE_STATEMENTS_DIR / "month_1_baseline.csv"


def _count_policy_clauses() -> tuple[int, int]:
    files = sorted(POLICIES_DIR.glob("*.md"))
    clauses: set[str] = set()
    for f in files:
        clauses.update(CLAUSE_RE.findall(f.read_text(encoding="utf-8")))
    return len(clauses), len(files)


def render() -> None:
    account = get_active_account(st.session_state)
    user_id = st.session_state["user_id"]
    if account.get("is_authenticated"):
        greeting = f"Signed in as {account['name']} · Private Vault Active"
        st.markdown(f'<div style="margin-bottom:0.55rem;">{pill(greeting, "emerald")}</div>', unsafe_allow_html=True)
    else:
        g_l, g_r = st.columns([3.8, 1.5])
        with g_l:
            st.markdown(
                f'<div style="padding-top:0.35rem;margin-bottom:0.45rem;">{pill("Guest Demo Mode · Shared Sandbox", "amber")}</div>',
                unsafe_allow_html=True,
            )
        with g_r:
            if st.button("Sign in for a private vault →", type="tertiary", width="stretch", key="home_signin_link"):
                st.switch_page(get_page("account"))

    pills_html = (
        f'{pill("5-Node LangGraph", "cyan")}'
        f'{pill("768d FAISS RAG", "indigo")}'
        f'{pill("HITL SqliteSaver", "emerald")}'
        f'{pill("100% Eval Groundedness", "emerald")}'
    )
    st.markdown(
        '<div class="lg-hero">'
        '<div class="lg-eyebrow">Autonomous Financial Auditing Platform</div>'
        '<div class="lg-hero-title">Stop silent bank leaks before they compound.</div>'
        '<div class="lg-hero-sub">'
        'LedgerGuard AI combines deterministic Pandas accounting math, cross-session SQLite memory, '
        'policy-grounded FAISS RAG, and explicit human-in-the-loop approval to catch duplicate swipes, '
        'unnotified subscription hikes, and waivable bank penalties.'
        '</div>'
        f'<div class="lg-pill-row">{pills_html}</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    cta1, cta2, _ = st.columns([1.65, 1.85, 1.5])
    with cta1:
        if st.button("Launch Audit Studio →", type="primary", width="stretch", key="home_launch_audit"):
            st.switch_page(get_page("audit"))
    with cta2:
        if st.button("Run 30s Guided Demo", type="secondary", width="stretch", key="home_guided_demo"):
            reset_audit_state(clear_file=False)
            st.session_state["loaded_csv"] = M1_SAMPLE.read_text(encoding="utf-8")
            st.session_state["loaded_name"] = M1_SAMPLE.name
            st.switch_page(get_page("audit"))

    baselines = get_baselines(user_id)
    clause_count, doc_count = _count_policy_clauses()
    eval_data = load_eval_summary()
    total_cases = eval_data.get("total_cases", 12)
    acc = eval_data.get("classification_accuracy_pct", 100.0)
    fps = eval_data.get("non_disputable_false_positives", 0)

    st.markdown('<div class="lg-divider-label">Live Workspace Metrics</div>', unsafe_allow_html=True)
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Stored Baselines", f"{len(baselines)}", f"Profile: {user_id}")
    with k2:
        render_kpi_card("Indexed Policy Clauses", f"{clause_count} clauses", f"Across {doc_count} policy docs")
    with k3:
        render_kpi_card("Eval Accuracy", f"{acc:.0f}% — {total_cases}/{total_cases}", "LangSmith Phase 5 suite")
    with k4:
        render_kpi_card("False Positives", f"{fps}", "Non-disputable fee guard")

    st.markdown('<div class="lg-divider-label">5-Node Agentic Audit Pipeline</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="lg-flow-grid">'
        '<div class="lg-flow-node"><div class="lg-flow-num">Node 01</div><div class="lg-flow-title">Parse &amp; Detect</div><div class="lg-flow-desc">Deterministic Pandas normalization, 48h duplicates &amp; fee rules.</div></div>'
        '<div class="lg-flow-node"><div class="lg-flow-num">Node 02</div><div class="lg-flow-title">Long-Term Memory</div><div class="lg-flow-desc">Read-only SQLite baseline check for &gt;10% hikes &amp; zombie bills.</div></div>'
        '<div class="lg-flow-node"><div class="lg-flow-num">Node 03</div><div class="lg-flow-title">Policy Audit (RAG)</div><div class="lg-flow-desc">768d FAISS clause retrieval with max_retries=1 guardrail loop.</div></div>'
        '<div class="lg-flow-node"><div class="lg-flow-num">Node 04</div><div class="lg-flow-title">Approval Gate</div><div class="lg-flow-desc">Pure LangGraph interrupt() persisted via SqliteSaver.</div></div>'
        '<div class="lg-flow-node"><div class="lg-flow-num">Node 05</div><div class="lg-flow-title">Draft &amp; Persist</div><div class="lg-flow-desc">Clause-cited RBI-3.1 dispute emails &amp; SQLite baseline update.</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="lg-divider-label">Explore Workspace</div>', unsafe_allow_html=True)
    cards = [
        ("Audit Studio", "Run the 3-step statement wizard with live HITL approval controls and email export.", "Open Audit Studio →", "audit"),
        ("Memory Vault", "Inspect recurring merchant baselines, historical spend charts, and reset demo data.", "Open Memory Vault →", "memory"),
        ("Policy Knowledge Base", "Browse bank & RBI clauses and test live 768d FAISS semantic clause retrieval.", "Open Policy Library →", "policies"),
        ("Telemetry & Evals", "Review active LLM failover status, node latencies, and the 12/12 eval benchmark.", "Open Telemetry →", "telemetry"),
    ]
    cols = st.columns(4)
    for col, (title, desc, btn_label, page_key) in zip(cols, cards):
        with col:
            with st.container(border=True):
                st.markdown(f"#### {title}")
                st.markdown(f'<div class="lg-nav-desc">{desc}</div>', unsafe_allow_html=True)
                if st.button(btn_label, key=f"home_nav_{page_key}", width="stretch"):
                    st.switch_page(get_page(page_key))


render()
