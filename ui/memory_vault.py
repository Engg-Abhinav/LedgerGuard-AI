"""Long-Term Memory Vault — SQLite Recurring Merchant Baselines."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from src.config import SAMPLE_STATEMENTS_DIR
from src.memory import get_baselines, reset_user_memory
from ui.theme import (
    get_page,
    render_kpi_card,
    render_page_header,
    reset_audit_state,
)

M1_SAMPLE = SAMPLE_STATEMENTS_DIR / "month_1_baseline.csv"


def render() -> None:
    user_id = st.session_state["user_id"]
    render_page_header(
        "Long-Term Memory Vault",
        f"Cross-session recurring merchant baselines persisted in SQLite for profile '{user_id}'.",
        eyebrow="SQLite Baseline Recall",
    )

    baselines = get_baselines(user_id)
    if not baselines:
        with st.container(border=True):
            st.markdown("### No recurring baselines stored yet")
            st.write(
                f"Profile **`{user_id}`** has an empty memory vault. Run the **Month 1 Baseline** "
                "statement in Audit Studio to establish normalized merchant averages so silent "
                "subscription hikes (>10%) and returning zombie charges are caught automatically."
            )
            if st.button("Load Month 1 Baseline in Audit Studio →", type="primary", width="stretch", key="mem_empty_cta"):
                reset_audit_state(clear_file=False)
                st.session_state["loaded_csv"] = M1_SAMPLE.read_text(encoding="utf-8")
                st.session_state["loaded_name"] = M1_SAMPLE.name
                st.switch_page(get_page("audit"))
        return

    df = pd.DataFrame(baselines)
    df["avg_amount"] = pd.to_numeric(df["avg_amount"], errors="coerce").fillna(0.0)
    df["occurrence_count"] = pd.to_numeric(df["occurrence_count"], errors="coerce").fillna(0).astype(int)

    total_merchants = len(df)
    total_spend = float(df["avg_amount"].sum())
    top_row = df.sort_values("avg_amount", ascending=False).iloc[0]
    total_occ = int(df["occurrence_count"].sum())

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Tracked Merchants", f"{total_merchants}", "Non-fee debit baselines")
    with k2:
        render_kpi_card("Total Baseline Spend (₹)", f"₹{total_spend:,.2f}", "Sum of avg recurring bills")
    with k3:
        render_kpi_card("Highest Recurring Bill", f"₹{float(top_row['avg_amount']):,.2f}", str(top_row["merchant"])[:26])
    with k4:
        render_kpi_card("Historical Occurrences", f"{total_occ}", "Total observations saved")

    st.markdown('<div class="lg-divider-label">Filter &amp; Inspect Baselines</div>', unsafe_allow_html=True)
    search = st.text_input(
        "Search merchant name",
        value="",
        placeholder="Filter merchants (e.g., CLOUDSTORAGE, NETFLIX, GYM)...",
        key="mem_search_input",
    ).strip().upper()

    filtered = df[df["merchant"].str.upper().str.contains(search, na=False)] if search else df
    filtered_display = filtered[["merchant", "avg_amount", "last_seen_date", "occurrence_count"]].sort_values(
        "avg_amount", ascending=False
    )

    with st.container(border=True):
        st.markdown("#### Stored Recurring Table")
        st.dataframe(
            filtered_display.rename(
                columns={
                    "merchant": "Merchant",
                    "avg_amount": "Avg Amount (₹)",
                    "last_seen_date": "Last Seen",
                    "occurrence_count": "Count",
                }
            ),
            width="stretch",
            hide_index=True,
            height=330,
        )

    st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("#### Top Recurring Merchants (₹)")
        st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)
        top_chart = filtered_display.head(10).copy()
        if not top_chart.empty:
            chart = (
                alt.Chart(top_chart)
                .mark_bar(color="#38BDF8", cornerRadiusEnd=6)
                .encode(
                    x=alt.X(
                        "avg_amount:Q",
                        title="Avg Amount (₹)",
                        scale=alt.Scale(nice=True, padding=0.05),
                        axis=alt.Axis(format=",.0f", labelColor="#94A3B8", titleColor="#CBD5E1", gridColor="rgba(148,163,184,0.12)"),
                    ),
                    y=alt.Y(
                        "merchant:N",
                        sort="-x",
                        title=None,
                        axis=alt.Axis(labelColor="#E2E8F0", labelLimit=210),
                    ),
                    tooltip=[
                        alt.Tooltip("merchant:N", title="Merchant"),
                        alt.Tooltip("avg_amount:Q", title="Avg Amount (₹)", format=",.2f"),
                        alt.Tooltip("occurrence_count:Q", title="Count"),
                    ],
                )
                .properties(height=320, padding={"left": 6, "top": 12, "right": 34, "bottom": 8})
                .configure_view(strokeWidth=0)
                .configure(background="transparent")
            )
            st.altair_chart(chart, width="stretch")
        else:
            st.caption("No merchants match your search filter.")

    a1, a2 = st.columns(2)
    with a1:
        if st.button("Reset Demo Memory", type="secondary", width="stretch", key="mem_page_reset"):
            deleted = reset_user_memory(user_id)
            reset_audit_state(clear_file=True)
            st.toast(f"Cleared {deleted} baseline(s) for '{user_id}'.", icon="🧹")
            st.rerun()
    with a2:
        if st.button("Run Next Month Audit →", type="primary", width="stretch", key="mem_page_audit"):
            st.switch_page(get_page("audit"))


render()
