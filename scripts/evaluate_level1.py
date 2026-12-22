"""Reproducible public development evaluation. Never mounted into the runtime image.

Truth stays in this evaluator. The portable engine receives observations only.
Requires the backend development environment, including pytest for fixture imports.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


def fixture(name: str) -> Any:
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "backend/tests/unit" / f"{name}.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def evaluate() -> dict[str, Any]:
    from custodian.monitor.detector import decide
    from custodian.portable_workflow import investigate_bundle

    examples = fixture("test_portable_workflow")
    detection = fixture("test_detector")
    classes = {
        "pipeline": "availability",
        "contract": "contract",
        "transformation": "query",
        "gcp_service": "availability",
        "access": "permission",
        "configuration": "configuration",
        "dependency_api": "rate_limit",
        "data_quality": "quality",
        "application": "application",
    }
    records = []
    for name, kind in classes.items():
        for variant in (0, 1):
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                _, save = examples.case(root, kind, variant)
                report = investigate_bundle(root, save(name))
                expected = "extractor" if variant == 0 else "warehouse/loader"
                selected = report["root_cause"]
                records.append(
                    {
                        "inventory": name,
                        "variant": variant,
                        "selected": report["outcome"] == "diagnosed",
                        "correct_component": bool(
                            selected and selected["component"] == expected
                        ),
                        "score": report["confidence"]["candidates"][0]["score"],
                        "latency_ms": report["usage"]["latency_ms"],
                        "tools": report["usage"]["tool_calls"],
                        "provider_requests": report["usage"]["provider_requests"],
                    }
                )
    negative = []
    for name in (
        "control",
        "baseline",
        "cause_time",
        "effect_binding",
        "healthy",
        "unknown",
    ):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document, save = examples.case(root)
            if name == "control":
                document["executions"].pop()
            elif name == "baseline":
                document["checks"][0]["expected"] = "unrelated"
            elif name == "cause_time":
                document["checks"][1]["effective_at"] = "2026-12-22T08:01:00Z"
            elif name == "effect_binding":
                document["executions"][2]["blocked_by"] = None
            elif name == "healthy":
                document["checks"][1]["failed"] = 0
                document["checks"][1]["observed"] = "allowed"
                for execution in document["executions"]:
                    execution.update(
                        state="succeeded",
                        output=execution["input"],
                        rejected=0,
                        blocked_by=None,
                    )
            else:
                document["checks"] = []
                for execution in document["executions"]:
                    execution["check_ids"] = []
            report = investigate_bundle(root, save("unfamiliar"))
            negative.append(
                {"case": name, "abstained": report["outcome"] == "inconclusive"}
            )
    healthy_windows = detected_healthy = detected_fault = 0
    for index in range(4):
        state = detection.baseline()
        for window in range(12, 32):
            values = (
                {}
                if index != 1
                else {
                    "ingestion_count": 180,
                    "output_count": 180,
                    "distinct_shipments": 60,
                }
            )
            if index == 3:
                values = {"duplicate_rate": 0.5}
            decisions = decide(
                detection.points(window, **values),
                state,
                values.get("ingestion_count", 90),
            )
            healthy_windows += 1
            detected_healthy += any(
                d.classification == "real_incident" for d in decisions
            )
    scenarios = (
        {"rejection_rate": 1},
        {"pipeline_error_rate": 1},
        {"duplicate_rate": 0.5, "completeness_ratio": 0.8, "output_count": 72},
        {"source_429_rate": 1},
        {"completeness_ratio": 0, "output_count": 0},
    )
    detection_records = []
    for values in scenarios:
        state = detection.baseline()
        classifications = []
        for window in (12, 13):
            decisions = decide(detection.points(window, **values), state, 90)
            classifications.extend(d.classification for d in decisions)
        detected_fault += "real_incident" in classifications
        detection_records.append(
            {"observations": values, "detected": "real_incident" in classifications}
        )
    return {
        "mode": "deterministic_public_development",
        "portable": records,
        "negative_cases": negative,
        "detection_cases": detection_records,
        "metrics": {
            "selected_correct": sum(r["correct_component"] for r in records),
            "diagnosable_cases": len(records),
            "selected_cases": sum(r["selected"] for r in records),
            "required_abstentions": len(negative),
            "actual_abstentions": sum(r["abstained"] for r in negative),
            "healthy_detection_windows": healthy_windows,
            "false_positive_windows": detected_healthy,
            "fault_scenarios": len(scenarios),
            "detected_scenarios": detected_fault,
        },
        "provider_requests": 0,
        "limitations": [
            "Cases exercise one bound-precondition mechanism across nine inventories.",
            "Class-wide, genuine cloud, Gemini and independent teammate accuracy are unestablished.",
            "Detection labels and fixture construction remain outside the runtime image.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate public deterministic Level 1 fixtures"
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = evaluate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["metrics"], indent=2))


if __name__ == "__main__":
    main()
