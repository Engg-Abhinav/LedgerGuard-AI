"""Account, Sign In, Sign Up & Private Audit History page."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from src.auth import (
    get_active_account,
    sign_in_email,
    sign_out_account,
    sign_up_email,
    sync_account_session,
    trigger_google_login,
)
from src.config import is_google_oidc_configured
from src.memory import get_audit_history, get_baselines, get_storage_backend_label
from ui.theme import get_page, pill, render_kpi_card, render_page_header


def _initials(name: str) -> str:
    parts = [p for p in name.strip().split() if p]
    if not parts:
        return "LG"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def _render_guest_auth() -> None:
    storage_label = get_storage_backend_label()
    google_ready = is_google_oidc_configured()

    _, mid, _ = st.columns([0.95, 1.85, 0.95])
    with mid:
        st.markdown(
            '<div style="text-align:center;margin:0.4rem 0 1.1rem 0;">'
            f'{pill("Private Multi-User Vault", "cyan")} {pill(storage_label, "indigo")}'
            '<div class="lg-page-title" style="margin-top:0.65rem;">Access Your Private Audit Vault</div>'
            '<div class="lg-page-sub" style="margin-bottom:0.2rem;">'
            'Isolate your recurring merchant baselines, statement audits, and dispute history in your own private vault.'
            '</div>'
            '</div>',
            unsafe_allow_html=True,
        )

        with st.container(border=True):
            st.markdown("#### Google Sign-In")
            if google_ready:
                if st.button("Continue with Google", type="primary", width="stretch", key="auth_google_btn"):
                    trigger_google_login()
            else:
                st.button(
                    "Continue with Google",
                    type="secondary",
                    width="stretch",
                    disabled=True,
                    key="auth_google_disabled",
                )
                st.markdown(
                    '<div style="text-align:center;margin-top:0.25rem;">'
                    f'{pill("Google OAuth activates automatically once [auth] secrets are added", "slate")}'
                    '</div>',
                    unsafe_allow_html=True,
                )

            st.markdown(
                '<div style="display:flex;align-items:center;gap:0.75rem;margin:1.1rem 0 0.85rem 0;">'
                '<div style="flex:1;height:1px;background:rgba(148,163,184,0.18);"></div>'
                '<span style="font-size:0.76rem;color:#94A3B8;text-transform:uppercase;letter-spacing:0.08em;">or continue with email</span>'
                '<div style="flex:1;height:1px;background:rgba(148,163,184,0.18);"></div>'
                '</div>',
                unsafe_allow_html=True,
            )

            tab_in, tab_up = st.tabs(["Sign In", "Create Account"])

            with tab_in:
                with st.form("email_sign_in_form", clear_on_submit=False):
                    in_email = st.text_input("Email Address", placeholder="you@company.com", key="signin_email")
                    in_password = st.text_input("Password", type="password", placeholder="Enter your password", key="signin_pw")
                    submitted_in = st.form_submit_button("Sign In", type="primary", width="stretch")
                if submitted_in:
                    ok, msg, profile = sign_in_email(in_email, in_password)
                    if ok and profile:
                        st.session_state["auth_user"] = profile
                        sync_account_session(st.session_state)
                        st.toast(f"Welcome back, {profile['name']}!", icon="👋")
                        st.switch_page(get_page("home"))
                    else:
                        st.warning(msg, icon="⚠️")

            with tab_up:
                with st.form("email_sign_up_form", clear_on_submit=False):
                    up_name = st.text_input("Display Name", placeholder="e.g., Alice Sharma", key="signup_name")
                    up_email = st.text_input("Email Address", placeholder="alice@company.com", key="signup_email")
                    up_password = st.text_input(
                        "Password (min 8 characters)",
                        type="password",
                        placeholder="At least 8 characters",
                        key="signup_pw",
                    )
                    up_confirm = st.text_input(
                        "Confirm Password",
                        type="password",
                        placeholder="Re-enter your password",
                        key="signup_pw_confirm",
                    )
                    submitted_up = st.form_submit_button("Create Account", type="primary", width="stretch")
                if submitted_up:
                    if up_password != up_confirm:
                        st.warning("Passwords do not match.", icon="⚠️")
                    else:
                        ok, msg, profile = sign_up_email(up_email, up_password, up_name)
                        if ok and profile:
                            st.session_state["auth_user"] = profile
                            sync_account_session(st.session_state)
                            st.toast(msg, icon="✅")
                            st.switch_page(get_page("home"))
                        else:
                            st.warning(msg, icon="⚠️")

        st.markdown("<div style='height:0.45rem;'></div>", unsafe_allow_html=True)
        if st.button("Continue in Guest Demo Mode →", type="secondary", width="stretch", key="auth_guest_continue"):
            st.switch_page(get_page("home"))


def _render_authenticated_profile(account: dict) -> None:
    user_id = account["user_id"]
    name = account.get("name", "Member")
    email = account.get("email", "")
    provider = account.get("provider", "email")
    provider_label = "Google OAuth" if provider == "google" else "Email Account"
    storage_label = get_storage_backend_label()

    baselines = get_baselines(user_id)
    history = get_audit_history(user_id, limit=20)

    render_page_header(
        "Account & Private Vault",
        "Your recurring merchant baselines and statement audit history are strictly isolated to this account.",
        eyebrow="Authenticated Session",
    )

    with st.container(border=True):
        a_col, info_col = st.columns([0.55, 4.45])
        with a_col:
            st.markdown(
                f'<div style="width:62px;height:62px;border-radius:50%;'
                f'background:linear-gradient(135deg,#38BDF8 0%,#6366F1 100%);'
                f'display:flex;align-items:center;justify-content:center;'
                f'font-size:1.35rem;font-weight:800;color:#F8FAFC;">'
                f'{html.escape(_initials(name))}</div>',
                unsafe_allow_html=True,
            )
        with info_col:
            st.markdown(
                f'<div style="font-size:1.35rem;font-weight:800;color:#F8FAFC;">{html.escape(name)}</div>'
                f'<div style="color:#94A3B8;font-size:0.9rem;margin-bottom:0.45rem;">{html.escape(email)}</div>'
                f'{pill(provider_label, "emerald")} {pill(storage_label, "indigo")} {pill("Private Vault Locked", "cyan")}',
                unsafe_allow_html=True,
            )

    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card("Saved Baselines", f"{len(baselines)}", "Private recurring merchants")
    with k2:
        render_kpi_card("Total Audits Run", f"{len(history)}", "Logged in audit history")
    with k3:
        render_kpi_card("Vault Status", "Isolated", f"Key: {user_id[:26]}")

    st.markdown('<div class="lg-divider-label">Personal Audit History</div>', unsafe_allow_html=True)
    with st.container(border=True):
        if history:
            hdf = pd.DataFrame(history)
            show_cols = [
                "created_at",
                "statement_name",
                "rows_parsed",
                "leaks_found",
                "disputable_amount",
                "drafts_generated",
                "active_provider",
            ]
            st.dataframe(
                hdf[show_cols].rename(
                    columns={
                        "created_at": "Timestamp",
                        "statement_name": "Statement",
                        "rows_parsed": "Rows",
                        "leaks_found": "Leaks",
                        "disputable_amount": "Disputable (₹)",
                        "drafts_generated": "Drafts",
                        "active_provider": "Provider",
                    }
                ),
                width="stretch",
                hide_index=True,
            )
        else:
            st.caption("No completed audits recorded yet. Launch Audit Studio to run your first statement audit.")

    b1, b2 = st.columns(2)
    with b1:
        if st.button("Launch Audit Studio →", type="primary", width="stretch", key="acct_to_audit"):
            st.switch_page(get_page("audit"))
    with b2:
        if st.button("Sign Out", type="secondary", width="stretch", key="acct_sign_out"):
            sign_out_account(st.session_state)
            st.toast("Signed out safely.", icon="👋")
            st.rerun()


def render() -> None:
    account = get_active_account(st.session_state)
    if account.get("is_authenticated"):
        _render_authenticated_profile(account)
    else:
        _render_guest_auth()


render()
