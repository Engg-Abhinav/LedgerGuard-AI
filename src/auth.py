"""Zero-cost multi-user authentication: Google OIDC, Email/PBKDF2, and Guest Demo."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from pathlib import Path
from typing import Any, MutableMapping

from src.config import is_google_oidc_configured
from src.memory import fetch_user_by_email, insert_user_record

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PBKDF2_ITERS = 260_000

GUEST_ACCOUNT: dict[str, Any] = {
    "user_id": "demo_user",
    "email": "",
    "name": "Guest Demo",
    "picture": "",
    "provider": "guest",
    "is_authenticated": False,
}

_AUDIT_SESSION_KEYS = (
    "step",
    "audit_step",
    "thread_id",
    "loaded_csv",
    "loaded_name",
    "paused_payload",
    "pending_interrupt",
    "final_result",
    "drafts",
    "active_telemetry",
    "toasted_failover_key",
    "rag_query",
    "rag_hits",
)


def _hash_password(password: str, salt_hex: str) -> str:
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        PBKDF2_ITERS,
    )
    return digest.hex()


def get_google_user() -> dict[str, Any] | None:
    """Return normalized Google OIDC user profile if signed in via Streamlit auth."""
    try:
        import streamlit as st

        user = getattr(st, "user", None)
        if not user or not getattr(user, "is_logged_in", False):
            return None
        email = str(getattr(user, "email", "") or "").strip().lower()
        if not email:
            return None
        name = str(getattr(user, "name", "") or email.split("@")[0]).strip()
        picture = str(getattr(user, "picture", "") or "").strip()
        return {
            "user_id": f"google:{email}",
            "email": email,
            "name": name,
            "picture": picture,
            "provider": "google",
            "is_authenticated": True,
        }
    except Exception:
        return None


def trigger_google_login() -> bool:
    """Launch Streamlit native Google OIDC login when [auth] secrets are configured."""
    if not is_google_oidc_configured():
        return False
    import streamlit as st

    st.login()
    return True


def trigger_google_logout() -> None:
    """Log out of Streamlit native Google OIDC safely."""
    try:
        import streamlit as st

        st.logout()
    except Exception:
        pass


def sign_up_email(
    email: str,
    password: str,
    display_name: str,
    db_path: str | Path | None = None,
) -> tuple[bool, str, dict[str, Any] | None]:
    """Create a PBKDF2-hashed email account inside Neon Postgres or SQLite."""
    norm_email = email.strip().lower()
    clean_name = display_name.strip()
    if not clean_name:
        return False, "Please enter your display name.", None
    if not EMAIL_RE.match(norm_email):
        return False, "Please enter a valid email address.", None
    if len(password) < 8:
        return False, "Password must be at least 8 characters long.", None

    if fetch_user_by_email(norm_email, db_path=db_path) is not None:
        return False, "An account with this email already exists. Please sign in.", None

    salt_hex = secrets.token_hex(16)
    pw_hash = _hash_password(password, salt_hex)
    user_id = f"email:{norm_email}"

    try:
        insert_user_record(
            email=norm_email,
            user_id=user_id,
            display_name=clean_name,
            password_hash=pw_hash,
            salt=salt_hex,
            provider="email",
            db_path=db_path,
        )
    except Exception as exc:
        if "unique" in str(exc).lower() or "duplicate" in str(exc).lower():
            return False, "An account with this email already exists. Please sign in.", None
        return False, f"Could not create account: {exc}", None

    profile = {
        "user_id": user_id,
        "email": norm_email,
        "name": clean_name,
        "picture": "",
        "provider": "email",
        "is_authenticated": True,
    }
    return True, "Account created — your private vault is ready!", profile


def sign_in_email(
    email: str,
    password: str,
    db_path: str | Path | None = None,
) -> tuple[bool, str, dict[str, Any] | None]:
    """Verify email/password using constant-time PBKDF2 digest comparison."""
    norm_email = email.strip().lower()
    if not EMAIL_RE.match(norm_email) or not password:
        return False, "Invalid email or password.", None

    record = fetch_user_by_email(norm_email, db_path=db_path)
    if not record:
        return False, "Invalid email or password.", None

    expected = str(record["password_hash"])
    actual = _hash_password(password, str(record["salt"]))
    if not hmac.compare_digest(expected, actual):
        return False, "Invalid email or password.", None

    profile = {
        "user_id": str(record["user_id"]),
        "email": str(record["email"]),
        "name": str(record["display_name"]),
        "picture": "",
        "provider": "email",
        "is_authenticated": True,
    }
    return True, "Signed in", profile


def get_active_account(session_state: MutableMapping[str, Any]) -> dict[str, Any]:
    """Resolve active identity: Google OIDC -> Email Auth -> Guest Demo."""
    google_user = get_google_user()
    if google_user is not None:
        return google_user
    auth_user = session_state.get("auth_user")
    if isinstance(auth_user, dict) and auth_user.get("is_authenticated") and auth_user.get("user_id"):
        return auth_user
    return dict(GUEST_ACCOUNT)


def clear_audit_session(session_state: MutableMapping[str, Any]) -> None:
    """Reset all in-flight audit state keys to guarantee strict cross-user isolation."""
    for key in _AUDIT_SESSION_KEYS:
        if key in session_state:
            if key == "step":
                session_state[key] = 1
            elif key in ("paused_payload", "final_result"):
                session_state[key] = None
            elif key == "active_telemetry":
                session_state[key] = {}
            elif key == "rag_hits":
                session_state[key] = []
            else:
                session_state[key] = ""


def sync_account_session(session_state: MutableMapping[str, Any]) -> dict[str, Any]:
    """Sync active user_id and wipe in-flight audit state whenever identity switches."""
    account = get_active_account(session_state)
    prev_user_id = session_state.get("_synced_user_id")
    curr_user_id = account["user_id"]
    if prev_user_id is not None and prev_user_id != curr_user_id:
        clear_audit_session(session_state)
        session_state["_close_account_popover"] = True
    session_state["user_id"] = curr_user_id
    session_state["_synced_user_id"] = curr_user_id
    session_state["active_account"] = account
    return account


def sign_out_account(session_state: MutableMapping[str, Any]) -> None:
    """Sign out of Email or Google OIDC and clear all user-specific session data."""
    was_google = get_google_user() is not None
    session_state.pop("auth_user", None)
    clear_audit_session(session_state)
    session_state["_close_account_popover"] = True
    session_state["user_id"] = GUEST_ACCOUNT["user_id"]
    session_state["_synced_user_id"] = GUEST_ACCOUNT["user_id"]
    session_state["active_account"] = dict(GUEST_ACCOUNT)
    if was_google:
        trigger_google_logout()
