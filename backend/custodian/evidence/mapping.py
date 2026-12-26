"""Independent source-contract checks over matched status-mapping populations."""

from typing import Any

from custodian.agent.tools import canonical


def valid_mapping(fact: dict[str, Any]) -> bool:
    import hashlib
    from datetime import datetime

    expected, observed = fact["expected_mapping"], fact["observed_counts"]
    total = sum(count for outputs in observed.values() for count in outputs.values())
    mismatches = sum(
        count
        for source, outputs in observed.items()
        for output, count in outputs.items()
        if expected.get(source) != output
    )
    first = fact.get("first_violation_at")
    return bool(
        expected
        and fact["authority_role"] == "bootstrap_owner"
        and fact["authority_ref"]
        and fact["contract_version"]
        and fact["expected_sha256"] == hashlib.sha256(canonical(expected).encode()).hexdigest()
        and datetime.fromisoformat(fact["valid_from"])
        <= datetime.fromisoformat(fact["bucket_start"])
        and total == fact["total"] > 0
        and mismatches == fact["mismatch_count"]
        and all(type(n) is int and n > 0 for outputs in observed.values() for n in outputs.values())
        and (
            (first is None and mismatches == 0)
            or (
                first is not None
                and mismatches > 0
                and datetime.fromisoformat(fact["bucket_start"])
                <= datetime.fromisoformat(first)
                < datetime.fromisoformat(fact["bucket_end"])
            )
        )
    )
