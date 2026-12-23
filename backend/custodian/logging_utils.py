"""Structured JSON logging with correlation IDs and secret redaction."""

from __future__ import annotations

import contextvars
import json
import logging
import re
from datetime import UTC, datetime
from typing import Any

correlation_id_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "correlation_id",
    default="",
)

# Match complete sensitive names and prefixed fields while keeping token counters.
SENSITIVE_KEY = re.compile(
    r"(?:^|[_ .-])(?:password|passwd|secret|token|api[_-]?key|authorization|"
    r"dsn|cookies?|ssn|phone|email|full_name|street_address|private_key)$",
    re.I,
)


def sensitive_key(key: str) -> bool:
    normalized = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", key)
    return SENSITIVE_KEY.search(normalized) is not None


# Keep escaped quote/backslash pairs inside JSON-encoded secret values.
_SENSITIVE_ASSIGNMENT = re.compile(
    r"(?P<prefix>\b[\w.-]*(?:password|passwd|secret|token|api[_-]?key|authorization|"
    r"dsn|cookies?|ssn|phone|email|full_name|street_address|private_key)"
    r"(?:\\?['\"])?\s*[:=]\s*)"
    r'(?P<value>\\"(?:\\\\\\"|\\\\|\\[^"\\]|[^\\\"])*\\"|'
    r"\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|"
    r"(?:Basic|Bearer)\s+[a-z0-9._~+/-]+=*|[^\s,;\"'}]+)",
    re.I,
)


def _redact_assignment(match: re.Match[str]) -> str:
    prefix, value = match.group("prefix", "value")
    key = re.split(r"[=:]", prefix, maxsplit=1)[0].strip().rstrip("\\\"'")
    if not sensitive_key(key):
        return match.group()
    if value.startswith('\\"'):
        return prefix + '\\"[REDACTED]\\"'
    if value.startswith(('"', "'")):
        return prefix + value[0] + "[REDACTED]" + value[0]
    return prefix + "[REDACTED]"


_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----[\s\S]*?"
        r"(?:-----END (?:[A-Z]+ )?PRIVATE KEY-----|$)"
    ),
    re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    re.compile(r"(?<!\w)(?:\+\d{1,3}[ -])?\(?\d{3}\)?[ -]\d{3}[ -]\d{4}\b"),
    re.compile(
        r"(?i)(?:full_name|street_address)\s*[:=]\s*"
        r"(?:\"[^\"]*\"|'[^']*'|[^\n,;]{1,240})"
    ),
    re.compile(r"(?i)bearer\s+[a-z0-9._~+/-]+=*"),
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"(AIza[0-9A-Za-z\-_]{20,})"),
    re.compile(r"(gsk_[0-9A-Za-z\-_]{16,})"),
    re.compile(r"(xai-[0-9A-Za-z\-_]{16,})"),
    re.compile(r"(gh[pousr]_[0-9A-Za-z]{20,})"),
    re.compile(r"(sk-[0-9A-Za-z\-_]{16,})"),
    re.compile(r"(postgres(?:ql)?(?:\+\w+)?://[^:\s]+:)([^@\s]+)(@)"),
)


def redact_text(value: str) -> str:
    """Mask potential API keys, bearer tokens, and DSN passwords."""
    redacted = _SENSITIVE_ASSIGNMENT.sub(_redact_assignment, value)
    for pattern in _SECRET_PATTERNS:
        if pattern.groups == 3:
            redacted = pattern.sub(r"\1[REDACTED]\3", redacted)
        elif pattern.groups == 2:
            redacted = pattern.sub(r"\1=[REDACTED]", redacted)
        else:
            redacted = pattern.sub("[REDACTED]", redacted)
    return redacted


class StructuredJsonFormatter(logging.Formatter):
    """Render logs as single-line JSON with safe redacted messages."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_text(record.getMessage()),
        }
        request_id = correlation_id_var.get()
        if request_id:
            payload["request_id"] = request_id
        if record.exc_info:
            payload["error_type"] = record.exc_info[0].__name__ if record.exc_info[0] else "Error"
        return json.dumps(payload, separators=(",", ":"), ensure_ascii=False)


def configure_logging(level: str = "INFO") -> None:
    """Configure root logger with structured JSON output."""
    root = logging.getLogger()
    root.setLevel(level)
    handler = logging.StreamHandler()
    handler.setFormatter(StructuredJsonFormatter())
    root.handlers.clear()
    root.addHandler(handler)
