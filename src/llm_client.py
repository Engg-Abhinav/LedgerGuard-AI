"""Structured LLM client with automatic Gemini-to-Groq quota failover."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, TypeVar

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from pydantic import BaseModel

from src.config import FALLBACK_MODEL, PRIMARY_MODEL, load_secrets

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

FAILOVER_MARKERS = (
    "429",
    "503",
    "504",
    "404",
    "resource_exhausted",
    "rate_limit",
    "rate limit",
    "quota",
    "deadline_exceeded",
    "deadline expired",
    "timeout",
    "timed out",
    "notfound",
    "not found",
    "serviceunavailable",
    "service unavailable",
)


def _is_failover_error(exc: Exception) -> bool:
    text = f"{type(exc).__name__}: {exc}".lower()
    return any(marker in text for marker in FAILOVER_MARKERS)


def _short_reason(exc: Exception, limit: int = 120) -> str:
    msg = " ".join(str(exc).split())
    return msg if len(msg) <= limit else f"{msg[: limit - 3]}..."


class FailoverStructuredLLM:
    """Wraps primary Gemini structured output with Groq automatic failover."""

    def __init__(self, primary: Any, fallback: Any, telemetry: dict[str, Any] | None = None) -> None:
        self.primary = primary
        self.fallback = fallback
        self.telemetry: dict[str, Any] = telemetry if telemetry is not None else {}
        self.telemetry.setdefault("active_provider", "gemini")
        self.telemetry.setdefault("failover_triggered", False)
        self.telemetry.setdefault("failover_notice", "")
        self.telemetry.setdefault("failover_events", [])

    @property
    def active_provider(self) -> str:
        return str(self.telemetry.get("active_provider", "gemini"))

    @property
    def failover_triggered(self) -> bool:
        return bool(self.telemetry.get("failover_triggered", False))

    @property
    def failover_notice(self) -> str:
        return str(self.telemetry.get("failover_notice", ""))

    def invoke(self, messages: Any) -> Any:
        """Invoke primary LLM; auto-switch to Groq and alert on failover errors."""
        if self.telemetry.get("failover_triggered") and self.telemetry.get("active_provider") == "groq":
            return self.fallback.invoke(messages)
        try:
            result = self.primary.invoke(messages)
            self.telemetry["active_provider"] = "gemini"
            return result
        except Exception as exc:
            if not _is_failover_error(exc):
                raise
            reason = _short_reason(exc)
            notice = (
                f"[ALERT][LLM FAILOVER] Gemini ({PRIMARY_MODEL}) unavailable/quota hit "
                f"({reason}). Automatically switched to Groq ({FALLBACK_MODEL})."
            )
            logger.warning(notice)
            print(notice)
            self.telemetry["active_provider"] = "groq"
            self.telemetry["failover_triggered"] = True
            self.telemetry["failover_notice"] = notice
            self.telemetry.setdefault("failover_events", []).append(
                {
                    "from_provider": "gemini",
                    "to_provider": "groq",
                    "reason": reason,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            )
            return self.fallback.invoke(messages)


def get_structured_llm(schema: type[T], telemetry: dict[str, Any] | None = None) -> FailoverStructuredLLM:
    """Create a schema-bound LLM client with automatic Gemini -> Groq failover."""
    load_secrets()
    primary = ChatGoogleGenerativeAI(model=PRIMARY_MODEL, max_retries=0, timeout=15).with_structured_output(schema)
    fallback = ChatGroq(model=FALLBACK_MODEL, temperature=0, max_retries=3, timeout=30).with_structured_output(
        schema, method="json_schema"
    )
    return FailoverStructuredLLM(primary=primary, fallback=fallback, telemetry=telemetry)
