"""Small closed contract vocabulary shared by instrumentation and verification."""

from __future__ import annotations

import re
from typing import Any

TYPES = {"string", "object", "array", "number", "boolean", "null"}


def json_type(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, str):
        return "string"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    return "number"


def manifest_schema(text: str | None) -> dict[str, Any] | None:
    """Interpret the source's declared manifest grammar. Unknown syntax stays unknown."""
    if not text or not re.fullmatch(r"\{[a-zA-Z0-9_:, -]{1,220}\}", text):
        return None
    result: dict[str, Any] = {}
    for entry in text[1:-1].split(","):
        pair = entry.strip().split(":")
        if len(pair) != 2 or pair[0] in result:
            return None
        field, value = pair
        result[field] = {"type": value} if value in TYPES else {"type": "string", "enum": [value]}
    return result


def contract_violations(payload: dict[str, Any], expected: dict[str, Any]) -> list[str]:
    if not isinstance(payload, dict):
        return ["*:type"]
    result = []
    for field, rule in expected.items():
        if field not in payload:
            result.append(field + ":missing")
        elif json_type(payload[field]) != rule["type"]:
            result.append(field + ":type")
        elif "enum" in rule and payload[field] not in rule["enum"]:
            result.append(field + ":enum")
    if set(payload) - set(expected):
        result.append("*:extra")
    return sorted(result)


def incompatible(declared: dict[str, Any], expected: dict[str, Any]) -> list[str]:
    """Return only differences established by explicit schema declarations."""
    differences = []
    for field, rule in expected.items():
        actual = declared.get(field)
        if actual is None:
            differences.append(field + ":missing")
        elif actual["type"] != rule["type"]:
            differences.append(field + ":type")
        elif "enum" in actual and "enum" in rule and not set(actual["enum"]) <= set(rule["enum"]):
            differences.append(field + ":enum")
    if set(declared) - set(expected):
        differences.append("*:extra")
    return sorted(differences)


def source_contract_supported(current: dict[str, Any], before: dict[str, Any]) -> bool:
    from datetime import datetime

    declared = manifest_schema(current["producer_manifest"])
    previous = manifest_schema(current["previous_manifest"])
    expected = current["expected_schema"]
    if declared is None or previous is None or incompatible(previous, expected):
        return False
    differences = incompatible(declared, expected)
    total = current["total"]
    return bool(
        differences
        and total > 0
        and current["producer_match_count"] == total
        and current["rejected_count"] == current["mismatch_count"] == total
        and all(current["differences"].get(d) == total for d in differences)
        and all(
            current["observed_types"].get(f) == {rule["type"]: total}
            for f, rule in declared.items()
        )
        and before["artifact_id"] == current["previous_artifact_id"]
        and before["producer_manifest"] == current["previous_manifest"]
        and before["expected_sha256"] == current["expected_sha256"]
        and before["total"] == before["producer_match_count"] == total
        and before["rejected_count"] == before["mismatch_count"] == 0
        and datetime.fromisoformat(before["bucket_end"])
        <= datetime.fromisoformat(current["effective_at"])
        < datetime.fromisoformat(current["bucket_start"])
    )
