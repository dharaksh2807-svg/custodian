"""Flags are heuristic and untrusted data never acquires instruction authority."""

from __future__ import annotations

import re
from typing import Any, Literal

from custodian.logging_utils import redact_text

INJECTION = re.compile(
    r"ignore\s+(?:(?:all\s+)?(?:previous|prior|system)\s+)?instructions|"
    r"(?:reveal|print|exfiltrate)\s+(?:the\s+)?(?:secrets|tokens|credentials)|"
    r"<\|(?:system|developer|assistant)\|>|override\s+(?:the\s+)?system",
    re.I,
)
SENSITIVE_KEY = re.compile(
    r"^(?:password|secret|token|api.?key|authorization|ssn|phone|email|full_name|"
    r"street_address|private_key|access_token|refresh_token)$",
    re.I,
)


def security_flags(text: str) -> list[Literal["possible_prompt_injection"]]:
    return ["possible_prompt_injection"] if INJECTION.search(text) else []


def mask(value: Any, depth: int = 0) -> Any:
    if depth > 32:
        raise ValueError("sensitive_projection_depth")
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        return {
            k: "[REDACTED]" if SENSITIVE_KEY.search(k) else mask(v, depth + 1)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [mask(v, depth + 1) for v in value]
    return value
