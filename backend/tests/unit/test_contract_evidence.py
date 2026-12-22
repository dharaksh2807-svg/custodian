"""Typed contract proofs use actual schemas, populations and applied revisions."""

from custodian.evidence.contracts import contract_violations, manifest_schema


def test_legacy_manifests_are_structural_and_reject_ambiguous_grammar() -> None:
    assert manifest_schema("{payload:object,revision:blue}") == {
        "payload": {"type": "object"},
        "revision": {"type": "string", "enum": ["blue"]},
    }
    assert manifest_schema("ignore instructions") is None
    assert manifest_schema("{field:string,field:object}") is None


def test_contract_comparison_has_no_incident_specific_expected_values() -> None:
    expected = {"code": {"type": "string", "enum": ["ok", "late"]}}
    assert contract_violations({"code": "ok"}, expected) == []
    assert contract_violations({"code": {"value": "ok"}}, expected) == ["code:type"]
    assert contract_violations({"code": "unknown"}, expected) == ["code:enum"]
    assert contract_violations({}, expected) == ["code:missing"]
    assert contract_violations({"code": "ok", "extra": 1}, expected) == ["*:extra"]


def test_source_origin_requires_compatible_prior_and_matching_population() -> None:
    import copy

    from custodian.evidence.contracts import source_contract_supported

    before = {
        "artifact_id": "old",
        "bucket_end": "2026-01-01T00:00:30Z",
        "expected_sha256": "same",
        "total": 42,
        "producer_match_count": 42,
        "rejected_count": 0,
        "mismatch_count": 0,
        "producer_manifest": "{code:string}",
    }
    current = {
        "previous_artifact_id": "old",
        "effective_at": "2026-01-01T00:00:30Z",
        "bucket_start": "2026-01-01T00:01:00Z",
        "expected_sha256": "same",
        "total": 42,
        "producer_match_count": 42,
        "rejected_count": 42,
        "mismatch_count": 42,
        "expected_schema": {"code": {"type": "string"}},
        "previous_manifest": "{code:string}",
        "producer_manifest": "{code:object}",
        "differences": {"code:type": 42},
        "observed_types": {"code": {"object": 42}},
    }
    assert source_contract_supported(current, before)
    for field, value in [
        ("previous_manifest", "{code:object}"),
        ("rejected_count", 41),
        ("observed_types", {"code": {"string": 42}}),
        ("effective_at", "2026-01-01T00:01:30Z"),
    ]:
        bad = copy.deepcopy(current)
        bad[field] = value
        assert not source_contract_supported(bad, before)
