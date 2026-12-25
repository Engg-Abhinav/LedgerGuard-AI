"""Policy Knowledge Base & Live 768d FAISS RAG Playground."""

from __future__ import annotations

import re

import streamlit as st

from src.config import POLICIES_DIR
from src.rag import retrieve_policy_hits
from ui.theme import pill, render_page_header

CLAUSE_RE = re.compile(r"\b((?:BFS|FX|RBI)-\d+\.\d+)\b")
DOC_TITLES = {
    "bank_fee_schedule.md": "Bank Fee Schedule",
    "forex_and_card_fees.md": "Forex & Card Fees",
    "chargeback_and_rbi_rules.md": "Chargeback & RBI Rules",
}
PRESET_QUERIES = [
    ("Min balance ₹590", "Minimum balance penalty ₹590"),
    ("Forex DCC 3.5%", "Forex DCC 3.5% markup"),
    ("Duplicate UPI 24h", "Duplicate UPI swipe within 24 hours"),
    ("Sub hike >10%", "Silent recurring subscription hike >10%"),
]


def _parse_policy_sections(markdown_text: str) -> list[tuple[str, str, str]]:
    sections: list[tuple[str, str, str]] = []
    for part in re.split(r"(?m)^(?=##\s+)", markdown_text):
        part = part.strip()
        if not part.startswith("## "):
            continue
        header, _, body = part.partition("\n")
        clean_header = header.lstrip("#").strip()
        match = CLAUSE_RE.search(clean_header)
        clause_id = match.group(1) if match else "POLICY"
        sections.append((clause_id, clean_header, body.strip()))
    return sections


def render() -> None:
    render_page_header(
        "Policy Knowledge Base & Live RAG",
        "Inspect indexed bank & RBI policy clauses and query the local 768d FAISS vector store live.",
        eyebrow="FAISS Semantic Retrieval",
    )

    st.markdown('<div class="lg-divider-label">Interactive Live FAISS Policy Search</div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.caption("Quick test queries:")
        row1 = st.columns(2)
        row2 = st.columns(2)
        for col, (chip_label, q_text) in zip(row1 + row2, PRESET_QUERIES):
            if col.button(chip_label, key=f"rag_preset_{q_text[:12]}", width="stretch"):
                st.session_state["rag_query"] = q_text
                try:
                    with st.spinner("Embedding query & searching FAISS index..."):
                        st.session_state["rag_hits"] = retrieve_policy_hits(q_text, k=3)
                except Exception as exc:
                    st.error(f"RAG search failed: {exc}")

        q_col, b_col = st.columns([3.4, 1.2])
        query_val = q_col.text_input(
            "Ask about a bank fee, waiver rule, or RBI deadline",
            value=st.session_state.get("rag_query", ""),
            placeholder="e.g., Is a repeat minimum balance penalty waivable?",
            key="rag_search_box",
            label_visibility="collapsed",
        )
        run_search = b_col.button("Search FAISS", type="primary", width="stretch", key="rag_search_btn")

        if run_search and query_val.strip():
            st.session_state["rag_query"] = query_val.strip()
            try:
                with st.spinner("Embedding query & searching FAISS index..."):
                    st.session_state["rag_hits"] = retrieve_policy_hits(query_val.strip(), k=3)
            except Exception as exc:
                st.error(f"RAG search failed: {exc}")

        hits = st.session_state.get("rag_hits") or []
        if hits:
            st.markdown(f"**Top {len(hits)} Matches for:** `{st.session_state.get('rag_query', '')}`")
            for rank, hit in enumerate(hits, start=1):
                rank_badge = f"#{rank} Match"
                clause_badge = f"Clause {hit['clause_id']}"
                score_badge = f"L2 Score: {hit['score']:.4f}"
                st.markdown(
                    f"{pill(rank_badge, 'cyan')} "
                    f"{pill(clause_badge, 'emerald')} "
                    f"{pill(hit['source'], 'indigo')} "
                    f"{pill(score_badge, 'slate')}",
                    unsafe_allow_html=True,
                )
                with st.container(border=True):
                    st.markdown(str(hit["content"]))
        else:
            st.caption("Click a preset chip or enter a query to inspect live FAISS chunk retrieval.")

    st.markdown('<div class="lg-divider-label">Indexed Policy Documents</div>', unsafe_allow_html=True)
    files = sorted(POLICIES_DIR.glob("*.md"))
    if not files:
        st.warning("No policy Markdown files found in `data/policies/`.")
        return

    tab_labels = [DOC_TITLES.get(f.name, f.name) for f in files]
    tabs = st.tabs(tab_labels)
    for tab, fpath in zip(tabs, files):
        with tab:
            raw_md = fpath.read_text(encoding="utf-8")
            sections = _parse_policy_sections(raw_md)
            for clause_id, heading, body in sections:
                with st.container(border=True):
                    st.markdown(
                        f'{pill(clause_id, "indigo")} {pill(fpath.name, "slate")}',
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"#### {heading}")
                    st.markdown(body)


render()
