"""LedgerGuard AI — Full-Width Multi-Page Executive Fintech Entrypoint."""

from __future__ import annotations

import streamlit as st

from src.config import load_secrets

# Load secrets (.env locally, st.secrets on Streamlit Cloud) before LangChain modules.
load_secrets()

st.set_page_config(
    page_title="LedgerGuard AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from src.auth import sync_account_session
from ui.theme import (
    init_session_state,
    inject_dynamic_background,
    inject_theme,
    render_failover_banner,
    render_footer,
    render_top_navbar,
)

init_session_state()
sync_account_session(st.session_state)
inject_theme()
inject_dynamic_background()

PAGES = {
    "home": st.Page("ui/home.py", title="Home", icon="🏠", default=True),
    "audit": st.Page("ui/audit_studio.py", title="Audit Studio", icon="🛡️"),
    "memory": st.Page("ui/memory_vault.py", title="Memory Vault", icon="🧠"),
    "policies": st.Page("ui/policy_library.py", title="Policy KB", icon="📚"),
    "telemetry": st.Page("ui/telemetry_evals.py", title="Telemetry", icon="📊"),
    "account": st.Page("ui/auth.py", title="Account", icon="🔐"),
}
st.session_state["_pages"] = PAGES

pg = st.navigation(list(PAGES.values()), position="hidden")

# Match active page key reliably for glowing navbar pill highlight.
active_key = "home"
for key, page_obj in PAGES.items():
    if pg == page_obj or pg.title == page_obj.title:
        active_key = key
        break

render_top_navbar(PAGES, active_key)
render_failover_banner(st.session_state.get("active_telemetry") or {})
pg.run()
render_footer()
