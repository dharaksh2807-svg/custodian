"""Flags are heuristic and untrusted data never acquires instruction authority."""

from __future__ import annotations

import re
from typing import Any, Literal

from custodian.logging_utils import redact_text, sensitive_key

INJECTION = re.compile(
    r"(?:ignore|disregard|forget)\s+(?:(?:all|the)\s+)?"
    r"(?:(?:previous|prior|system)\s+)?instructions|"
    r"(?:reveal|print|exfiltrate)\s+(?:the\s+)?(?:secrets|tokens|credentials)|"
    r"<\|(?:system|developer|assistant)\|>|<\|im_start\|>\s*(?:system|developer)|"
    r"override\s+(?:the\s+)?system",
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
        named_secret = isinstance(value.get("attribute"), str) and sensitive_key(value["attribute"])
        return {
            k: "[REDACTED]"
            if sensitive_key(k) or (k == "value" and named_secret)
            else mask(v, depth + 1)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [mask(v, depth + 1) for v in value]
    return value
