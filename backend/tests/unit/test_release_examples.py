"""Public synthetic release examples. No provider calls or hidden-case claims."""

import hashlib
import json
from pathlib import Path

import pytest
from custodian.agent.imported_facts import Facts
from custodian.portable import Bundle
from custodian.portable_workflow import Telemetry, investigate_bundle

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize(
    "name,outcome,playbook,component",
    [
        ("warehouse-quorum", "diagnosed", "configuration", "warehouse/loader"),
        ("unfamiliar-cache", "inconclusive", "generic", None),
        ("sample-01", "diagnosed", "generic", "warehouse/loader"),
        ("sample-02", "inconclusive", "generic", None),
    ],
)
def test_release_examples_preserve_source_and_truthful_outcomes(
    name: str, outcome: str, playbook: str, component: str | None
) -> None:
    root = ROOT / "examples/portable" / name
    original = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir()}
    report = investigate_bundle(root, "bundle.json")
    assert report["outcome"] == outcome
    assert report["playbook"] == playbook
    assert report["execution_mode"] == "deterministic_snapshot"
    assert report["usage"]["provider_requests"] == 0
    assert report["usage"]["tool_calls"] == len(report["evidence"]["observations"]) + 1
    assert (report["root_cause"] or {}).get("component") == component
    assert original == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir()}
    if component:
        assert "synthetic-private-release-value" not in json.dumps(report)
        assert "synthetic@example.invalid" not in json.dumps(report)
        assert any(o["security_flags"] for o in report["evidence"]["observations"])
        assert report["confidence"]["candidates"][0]["score"] == 100


@pytest.mark.parametrize(
    "name,model",
    [
        ("custodian-bundle-1", Bundle),
        ("portable-telemetry-1", Telemetry),
        ("portable-facts-1", Facts),
    ],
)
def test_published_schemas_match_current_models(name, model) -> None:
    assert (
        json.loads((ROOT / f"docs/schemas/{name}.schema.json").read_text())
        == model.model_json_schema()
    )


def test_release_examples_have_separate_case_identity_and_evidence() -> None:
    base = ROOT / "examples/portable"
    first = investigate_bundle(base / "warehouse-quorum", "bundle.json")
    second = investigate_bundle(base / "unfamiliar-cache", "bundle.json")
    assert first["case_id"] != second["case_id"]
    assert "warehouse/loader" not in json.dumps(second["evidence"])
    assert all(o["path"] != "repository.txt" for o in second["evidence"]["observations"])
