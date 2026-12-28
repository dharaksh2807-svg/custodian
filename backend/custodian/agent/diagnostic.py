"""Reference-based model proposals translated into the unchanged verification contract."""

from __future__ import annotations

import hashlib
import json
import math
import re
from copy import deepcopy
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from custodian.agent.contracts import (
    Claim,
    DiagnosticHypotheses,
    DiagnosticProposal,
    Draft,
    DraftRejected,
    FactSelection,
    issue,
)
from custodian.agent.tool_contracts import ToolResponse
from custodian.agent.tools import canonical
from custodian.evidence.ledger import observation_key, utc
from custodian.evidence.validator import COUNT_FIELDS, IDENTITIES, TIME_FIELDS

VERSION = "diagnostic-references-v22"
TIME_FIELD_ORDER = (
    "start",
    "bucket_start",
    "effective_at",
    "event_at",
    "ingested_at",
    "occurred_at",
    "first_429_at",
    "first_violation_at",
    "bucket_end",
    "end",
)
COMPACT_MECHANISMS = {
    "filtering": (
        "exclusion diff + preceding artifact + unique eligible loss + duplicate reconciliation"
    ),
    "contract_mismatch": (
        "matched contract violations or typed source revision + stable expected contract"
    ),
    "duplication": "positive duplicate quality + duplicate input count at rule owner",
    "throttling": "unfiltered 429 count + source_429_rate breach",
    "dependency_failure": "failed upstream run + downstream impact",
    "mapping": "owner expected mapping + matched status counts + applied artifact + mismatches",
    "demand_change": "unsupported without bound demand observation",
    "other": "unsupported",
}
THRESHOLD_FIELDS = {
    "completeness_ratio": "completeness",
    "rejection_rate": "rate",
    "duplicate_rate": "rate",
    "source_429_rate": "rate",
    "invalid_sequence_rate": "invalid_sequence_rate",
    "freshness_lag_s": "freshness_s",
}
IDENTIFIER = re.compile(r"^(?:[0-9a-f]{64}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})$", re.I)
EXACT_FIELDS = {
    "mapping": {
        "mismatch_count": "rule_violation_observed",
        "total": "rule_violation_observed",
        "artifact_id": "artifact_change_observed",
        "contract_id": "artifact_change_observed",
        "contract_version": "artifact_change_observed",
        "expected_sha256": "artifact_change_observed",
    },
    "metric": {"value": "metric_value_observed"},
    "run": {"status": "error_code_observed"},
    "log": {"event_code": "error_code_observed", "level": "error_code_observed"},
    "quality": {"violations": "rule_violation_observed"},
    "change": dict.fromkeys(
        (
            "artifact_id",
            "previous_artifact_id",
            "sha256",
            "version",
            "effective_at",
            "sanitized_diff",
        ),
        "artifact_change_observed",
    ),
    "contract": {
        "mismatch_count": "rule_violation_observed",
        **dict.fromkeys(
            (
                "artifact_id",
                "previous_artifact_id",
                "expected_sha256",
                "producer_manifest",
                "previous_manifest",
            ),
            "artifact_change_observed",
        ),
    },
    "sample": dict.fromkeys(
        (
            "status",
            "source_version",
            "status_data_type",
            "contract_data_type",
            "event_at",
            "ingested_at",
        ),
        "sample_value_observed",
    ),
}


def reject(code: str, path: list[str | int] | None = None) -> DraftRejected:
    return DraftRejected(
        [
            issue(
                "diagnostic_reference",
                code,
                path or [],
                "Correct this selection using the same fact's choices/times. Graph edges "
                "supply no run status or diagnostic time. A binding error does not establish "
                "missing evidence. Preserve supported claims. Abstain only when the "
                "required observation is genuinely unavailable, then use hypotheses null and "
                "explicit missing_evidence.",
            )
        ]
    )


def model_schema(
    catalog: FactCatalog | None = None,
    context: dict[str, Any] | None = None,
    *,
    compact_selections: bool = False,
) -> dict[str, Any]:
    """Use a small JSON Schema subset. Complete bounds remain enforced on the host."""

    def convert(node: Any) -> Any:
        if isinstance(node, list):
            return [convert(item) for item in node]
        if not isinstance(node, dict):
            return node
        result = {
            key: convert(value)
            for key, value in node.items()
            if key
            not in {
                "title",
                "default",
                "pattern",
                "format",
                "minLength",
                "maxLength",
                "minimum",
                "maximum",
                *(["description"] if compact_selections else []),
            }
        }
        if "properties" in result:
            result["required"] = list(result["properties"])
            result["additionalProperties"] = False
        return result

    schema = dict(convert(DiagnosticProposal.model_json_schema()))
    if catalog is not None:
        choices = catalog.observations(context or {})
        selection = schema["$defs"]["DiagnosticSelection"]["properties"]
        labels = sorted(
            {
                value["field"] + " " + value["test"]
                for value in choices.values()
                if value["test"] != "time"
            }
        )
        if labels:
            selection["observation"]["enum"] = labels
        observation_refs = sorted({v["fact"] for v in choices.values() if v["test"] != "time"})
        time_refs = sorted({v["fact"] for v in choices.values() if v["test"] == "time"})
        if observation_refs:
            selection["fact"]["enum"] = observation_refs
        if time_refs:
            schema["$defs"]["DiagnosticTimeReference"]["properties"]["fact"]["enum"] = time_refs
        origins = [
            row["ref"]
            for row in catalog.data
            if row["owner"] is not None and row["ref"] in observation_refs
        ]
        if origins:
            schema["$defs"]["DiagnosticHypothesis"]["properties"]["origin"]["enum"] = origins
        edges = [row["ref"] for row in catalog.data if row["fact"]["kind"] == "edge"]
        if edges:
            schema["properties"]["depends_on_edges"]["items"]["enum"] = edges
        if compact_selections:
            schema["properties"]["limitations"] = {
                "type": "string",
                "minLength": 1,
                "maxLength": 600,
            }
            observations = [
                ref
                for ref, value in catalog.scoped_observations(context or {}).items()
                if value["test"] != "time"
            ]
            for name, references in (
                ("DiagnosticObservationChoice", observations),
                ("DiagnosticChronologyChoice", list(catalog.chronologies(context or {}))),
            ):
                schema["$defs"][name] = {
                    "type": "string",
                    **({"enum": references} if references else {}),
                }
            claims = schema["$defs"]["DiagnosticClaims"]["properties"]
            for role in claims:
                claims[role] = {
                    "anyOf": [
                        {
                            "$ref": "#/$defs/DiagnosticChronologyChoice"
                            if role == "temporal"
                            else "#/$defs/DiagnosticObservationChoice"
                        },
                        {"type": "null"},
                    ]
                }
            scoped = catalog.scoped_observations(context or {})
            role_kinds = {
                "symptom": {"metric"},
                "impact": {"run", "count", "quality", "mapping", "requests"},
                "change": {"change", "contract", "mapping"},
            }
            for role, kinds in role_kinds.items():
                refs = [
                    ref
                    for ref in observations
                    if catalog.resolve(scoped[ref]["fact"])["fact"]["kind"] in kinds
                ]
                if refs:
                    name = "Diagnostic" + role.title() + "Choice"
                    schema["$defs"][name] = {"type": "string", "enum": refs}
                    claims[role]["anyOf"][0] = {"$ref": "#/$defs/" + name}
            hypothesis = schema["$defs"]["DiagnosticHypothesis"]
            hypothesis["properties"].pop("origin")
            hypothesis["required"].remove("origin")
            causes = catalog.cause_choices(context or {})
            schema["$defs"]["DiagnosticCauseChoice"] = {
                "type": "string",
                **({"enum": list(causes)} if causes else {}),
            }
            hypothesis["properties"].pop("mechanism")
            hypothesis["required"].remove("mechanism")
            hypothesis["properties"]["cause"] = {"$ref": "#/$defs/DiagnosticCauseChoice"}
            hypothesis["required"].append("cause")
            claims.pop("mechanism")
            schema["$defs"]["DiagnosticPrimaryClaims"] = deepcopy(
                schema["$defs"]["DiagnosticClaims"]
            )
            primary_claims = schema["$defs"]["DiagnosticPrimaryClaims"]
            primary_claims["required"].remove("mechanism")
            primary_claims["properties"].pop("alternative")
            primary_claims["required"].remove("alternative")
            for role in ("symptom", "impact"):
                primary_claims["properties"][role] = claims[role]["anyOf"][0]
            schema["$defs"]["DiagnosticClaims"]["required"].remove("mechanism")
            schema["$defs"]["DiagnosticRivalClaims"] = deepcopy(schema["$defs"]["DiagnosticClaims"])
            schema["$defs"]["DiagnosticRivalClaims"]["properties"]["alternative"] = claims[
                "alternative"
            ]["anyOf"][0]
            primary = deepcopy(hypothesis)
            primary["properties"]["claims"] = {"$ref": "#/$defs/DiagnosticPrimaryClaims"}
            for field in ("status", "missing"):
                primary["properties"].pop(field)
                primary["required"].remove(field)
            schema["$defs"]["DiagnosticPrimaryHypothesis"] = primary
            hypothesis["properties"]["claims"] = {"$ref": "#/$defs/DiagnosticRivalClaims"}
            hypothesis["properties"]["missing"] = {"type": "string", "maxLength": 600}
            schema["$defs"].pop("DiagnosticClaims")
            sides = schema["$defs"]["DiagnosticHypotheses"]["properties"]
            sides["leading"] = {"$ref": "#/$defs/DiagnosticPrimaryHypothesis"}
            sides["rival"] = {"$ref": "#/$defs/DiagnosticHypothesis"}
            sides["coexisting"] = {"anyOf": [sides["leading"], {"type": "null"}]}
            if not causes:
                schema["properties"]["hypotheses"] = {"type": "null"}
                schema["properties"]["outcome"]["enum"] = ["inconclusive"]
                schema["properties"]["missing_evidence"]["minItems"] = 1
            for name in ("DiagnosticSelection", "DiagnosticTemporal", "DiagnosticTimeReference"):
                schema["$defs"].pop(name)
    return schema


def policy() -> dict[str, str]:
    return {
        "version": VERSION,
        "implementation_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "schema_sha256": hashlib.sha256(canonical(model_schema()).encode()).hexdigest(),
        "contracts_sha256": hashlib.sha256(
            Path(__file__).with_name("contracts.py").read_bytes()
        ).hexdigest(),
        "prompt_sha256": hashlib.sha256(
            Path(__file__).with_name("prompts.py").read_bytes()
        ).hexdigest(),
    }


def packet(
    context: dict[str, Any],
    captures: list[ToolResponse],
    hypotheses: str,
    repair_errors: list[dict[str, Any]],
    previous_hypotheses: DiagnosticHypotheses | dict[str, Any] | None = None,
    *,
    compact_selections: bool = False,
) -> str:
    from custodian.logging_utils import redact_text

    catalog = FactCatalog(captures)
    from custodian.evidence.causal import MECHANISMS

    prior_selections = previous_hypotheses
    if isinstance(previous_hypotheses, DiagnosticHypotheses):
        prior_selections = previous_hypotheses.model_dump(mode="json")
        for hypothesis in prior_selections.values():
            if hypothesis is None:
                continue
            hypothesis.pop("reason")
            hypothesis.pop("missing")
            hypothesis["claims"] = {
                kind: selections for kind, selections in hypothesis["claims"].items() if selections
            }
            for selections in hypothesis["claims"].values():
                for selection in selections:
                    selection.pop("reason")
    signal = context.get("signal", {})
    signal_id = signal.get("metric_source_ids", {}).get("metric_id")
    view = catalog.model_view(context)
    if compact_selections:
        choices = catalog.scoped_observations(context)
        for row in view:
            row["data"] = {
                key: value
                for key, value in row["data"].items()
                if key not in {"metric_id", "change_id", "log_id", "edge_id", "record_id"}
            }
            row["choices"] = {
                ref: (
                    value["field"]
                    if value["test"] in ("observed", "ratio", "delta")
                    else value["field"] + " " + value["test"]
                )
                for ref, value in choices.items()
                if value["fact"] == row["ref"] and value["test"] != "time"
            }
            row.pop("times")
    thresholds = context.get("diagnostic_thresholds", signal.get("thresholds", {}))
    if compact_selections and isinstance(thresholds, dict):
        threshold_key = THRESHOLD_FIELDS.get(signal.get("metric_name", ""))
        thresholds = {
            key: value for key, value in thresholds.items() if key in ("version", threshold_key)
        }
    return canonical(
        {
            "diagnostic_contract": VERSION,
            "signal": {
                key: value
                for key, value in signal.items()
                if key not in ("signal_id", "metric_source_ids")
            }
            | {
                "thresholds": thresholds,
                "baseline": context.get("diagnostic_baseline", signal.get("baseline")),
            },
            "signal_fact": next(
                (row["ref"] for row in catalog.data if row["fact"].get("metric_id") == signal_id),
                None,
            ),
            "fact_catalog": view,
            "residual_populations": catalog.populations(context),
            **(
                {"mapping_comparisons": catalog.mapping_comparisons(context)}
                if any(row["fact"]["kind"] == "mapping" for row in catalog.data)
                else {}
            ),
            **(
                {
                    "selection_contract": "context_bound_roles",
                    "chronology_columns": [
                        "cause_fact",
                        "cause_field",
                        "effect_fact",
                        "effect_field",
                    ],
                    "chronology_choices": {
                        ref: [
                            pair["cause"]["fact"],
                            pair["cause"]["time"],
                            pair["effect"]["fact"],
                            pair["effect"]["time"],
                        ]
                        for ref, pair in catalog.chronologies(context).items()
                    },
                }
                if compact_selections
                else {}
            ),
            "edge_refs": [row["ref"] for row in catalog.data if row["fact"]["kind"] == "edge"],
            "mechanisms": COMPACT_MECHANISMS if compact_selections else MECHANISMS,
            **(
                {
                    "count_grains": {
                        "accepted_count": "raw accepted incl duplicates",
                        "duplicate_count": "raw repeats",
                        "upstream_count": "population.stage_a",
                        "downstream_count": "population.stage_b",
                        "filtered_or_unemitted_count": "unique eligible minus emitted",
                    }
                }
                if compact_selections
                else {}
            ),
            "coverage": context.get("host_collection", {}),
            "hypotheses": redact_text(hypotheses),
            "repair_errors": repair_errors,
            "previous_model_hypotheses_untrusted": prior_selections,
            "output_contract": {
                "schema": model_schema(catalog, context, compact_selections=compact_selections)
            },
        }
    )


def repair_hypotheses(raw: str) -> dict[str, Any] | None:
    """Retain bounded public model selections, including invalid IDs, for one repair."""
    from custodian.logging_utils import redact_text

    if len(raw.encode()) > 24000:
        return None
    try:
        value = json.loads(redact_text(raw))
    except (ValueError, RecursionError):
        return None
    hypotheses = value.get("hypotheses") if isinstance(value, dict) else None
    if not isinstance(hypotheses, dict):
        return None
    result = {}
    for side in ("leading", "rival", "coexisting"):
        hypothesis = hypotheses.get(side)
        if not isinstance(hypothesis, dict):
            continue
        retained = {
            key: hypothesis[key]
            for key in ("origin", "component", "mechanism", "cause", "status")
            if key in hypothesis
        }
        if "cause" in hypothesis and isinstance(hypothesis.get("missing"), str):
            retained["missing"] = hypothesis["missing"]
        claims = hypothesis.get("claims")
        if isinstance(claims, dict):
            retained["claims"] = {}
            for role, selections in claims.items():
                if role not in (
                    "symptom",
                    "mechanism",
                    "change",
                    "impact",
                    "temporal",
                    "alternative",
                ):
                    continue
                if selections is None or isinstance(selections, str):
                    retained["claims"][role] = selections
                elif isinstance(selections, list):
                    retained["claims"][role] = [
                        selection
                        if isinstance(selection, str)
                        else {
                            key: selection[key]
                            for key in ("fact", "observation", "cause", "effect", "relation")
                            if key in selection
                        }
                        for selection in selections
                        if isinstance(selection, (dict, str))
                    ]
        result[side] = retained
    try:
        return result if result and len(canonical(result).encode()) <= 4096 else None
    except (ValueError, RecursionError):
        return None


def parse_proposal(raw: str, catalog: FactCatalog, context: dict[str, Any]) -> DiagnosticProposal:
    """Expand context-bound choice IDs before applying the existing strict contract."""
    try:
        decoded = json.loads(raw)
    except (ValueError, RecursionError):
        # Preserve the normal structured JSON-validation error and repair path.
        return DiagnosticProposal.model_validate_json(raw)
    if isinstance(decoded, dict) and isinstance(decoded.get("limitations"), str):
        decoded["limitations"] = [decoded["limitations"]]
    return DiagnosticProposal.model_validate(expand_selections(decoded, catalog, context))


def expand_selections(payload: Any, catalog: FactCatalog, context: dict[str, Any]) -> Any:
    """Normalize only selections so a repair can retain valid partial hypotheses."""
    if not isinstance(payload, dict) or not isinstance(payload.get("hypotheses"), dict):
        return payload
    choices = catalog.observations(context)
    scoped_choices = catalog.scoped_observations(context)
    chronology = catalog.chronologies(context)
    causes = catalog.cause_choices(context)

    def resolve(ref: str, path: list[str | int], *, temporal: bool) -> dict[str, Any]:
        value = choices.get(ref)
        if value is None or (value["test"] == "time") != temporal:
            raise reject("unknown_observation_reference", path)
        return value

    for hypothesis_name, hypothesis in payload["hypotheses"].items():
        if not isinstance(hypothesis, dict) or not isinstance(hypothesis.get("claims"), dict):
            continue
        if "cause" in hypothesis:
            path = ["hypotheses", hypothesis_name, "cause"]
            reference = hypothesis.pop("cause")
            if not isinstance(reference, str) or reference not in causes:
                raise reject("unknown_cause_reference", path)
            if any(key in hypothesis for key in ("component", "origin", "mechanism")) or (
                "mechanism" in hypothesis["claims"]
            ):
                raise reject("ambiguous_cause_selection", path)
            binding = causes[reference]
            hypothesis.update(component=binding["component"], mechanism=binding["mechanism"])
            hypothesis["claims"]["mechanism"] = binding["observation"]
            if hypothesis_name in ("leading", "coexisting"):
                hypothesis.setdefault("status", "candidate")
                hypothesis.setdefault("missing", [])
                hypothesis["claims"].setdefault("alternative", None)
            if isinstance(hypothesis.get("missing"), str):
                missing = hypothesis["missing"].strip()
                if not missing and hypothesis.get("status") == "insufficient":
                    raise reject(
                        "missing_rival_evidence", ["hypotheses", hypothesis_name, "missing"]
                    )
                hypothesis["missing"] = [missing] if missing else []
        for kind, selections in hypothesis["claims"].items():
            scalar_role = selections is None or isinstance(selections, str)
            if scalar_role:
                selections = [] if selections is None else [selections]
                hypothesis["claims"][kind] = selections
            if not isinstance(selections, list):
                continue
            for index, selected in enumerate(selections):
                path = ["hypotheses", hypothesis_name, "claims", kind]
                if not scalar_role:
                    path.append(index)
                if isinstance(selected, str):
                    relation = (
                        "contradicts" if hypothesis.get("status") == "contradicted" else "supports"
                    )
                    selected = {"relation": relation, "reason": hypothesis.get("reason")}
                    reference = selections[index]
                    if kind == "temporal":
                        if reference not in chronology:
                            raise reject("unknown_chronology_reference", path)
                        selected.update(chronology[reference])
                    else:
                        if reference not in scoped_choices:
                            raise reject("incompatible_observation_scope", path)
                        value = resolve(reference, path, temporal=False)
                        selected.update(
                            fact=value["fact"], observation=value["field"] + " " + value["test"]
                        )
                    selections[index] = selected
                if not isinstance(selected, dict):
                    continue
                if kind == "temporal":
                    for side in ("cause", "effect"):
                        if isinstance(selected.get(side), str):
                            value = resolve(
                                selected[side],
                                ["hypotheses", hypothesis_name, "claims", kind, index, side],
                                temporal=True,
                            )
                            selected[side] = dict(fact=value["fact"], time=value["field"])
                elif "fact" not in selected and isinstance(selected.get("observation"), str):
                    value = resolve(
                        selected["observation"],
                        ["hypotheses", hypothesis_name, "claims", kind, index, "observation"],
                        temporal=False,
                    )
                    selected.update(
                        fact=value["fact"], observation=value["field"] + " " + value["test"]
                    )
        if "component" in hypothesis:
            component = hypothesis.pop("component")
            owned = [
                selected["fact"]
                for selections in hypothesis["claims"].values()
                if isinstance(selections, list)
                for selected in selections
                if isinstance(selected, dict)
                and type(selected.get("fact")) is int
                and catalog.resolve(selected["fact"])["owner"] == component
            ]
            if "origin" in hypothesis or not owned:
                raise reject("unbound_causal_origin", ["hypotheses", hypothesis_name, "component"])
            hypothesis["origin"] = owned[0]
    return payload


class FactCatalog:
    def __init__(self, captures: list[ToolResponse]):
        self.data: list[dict[str, Any]] = []
        self.captures: dict[str, ToolResponse] = {}
        for capture in captures:
            key = str(capture.call_id)
            if key in self.captures:
                if self.captures[key] != capture:
                    raise reject("ambiguous_capture")
                continue
            self.captures[key] = capture
            if capture.status not in ("ok", "partial") or not capture.facts:
                continue
            if len(capture.evidence_ids) != 1 or len(capture.source_refs) != 1:
                raise reject("ambiguous_evidence")
            for typed in capture.facts:
                fact = typed.model_dump(mode="json")
                facts = (
                    [dict(kind="edge", **edge) for edge in fact["edges"]]
                    if fact["kind"] == "dependency"
                    else [fact]
                )
                for value in facts:
                    self.data.append(
                        {
                            "ref": len(self.data),
                            "capture": key,
                            "evidence_id": str(capture.evidence_ids[0]),
                            "owner": None
                            if value["kind"] == "edge"
                            else value.get(
                                "component",
                                value.get("component_id", capture.source_refs[0].component_id),
                            ),
                            "complete": capture.status == "ok" and not capture.truncated,
                            "fact": value,
                            "observation_key": observation_key(
                                value, capture.source_refs[0].model_dump(mode="json")
                            ),
                        }
                    )
        if len(self.data) > 4096:
            raise reject("catalog_size")

    def resolve(self, reference: Any) -> dict[str, Any]:
        if type(reference) is not int or not 0 <= reference < len(self.data):
            raise reject("unknown_fact_reference")
        return self.data[reference]

    def model_view(self, context: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        aliases: dict[str, str] = {}

        def encode(value: Any) -> Any:
            if isinstance(value, str):
                if IDENTIFIER.fullmatch(value):
                    return aliases.setdefault(value, f"~id{len(aliases)}")
                return "~" + value if value.startswith("~") else value
            if isinstance(value, list):
                return [encode(item) for item in value]
            if isinstance(value, dict):
                return {key: encode(value[key]) for key in sorted(value)}
            return value

        choices = self.observations(context or {})
        return list(
            encode(
                [
                    {
                        "ref": row["ref"],
                        "owner": row["owner"],
                        "complete": row["complete"],
                        "scope": (
                            "signal_window"
                            if row["fact"].get("pipeline_run_id")
                            == (context or {})
                            .get("signal", {})
                            .get("metric_source_ids", {})
                            .get("pipeline_run_id")
                            and row["fact"].get("pipeline_run_id") is not None
                            else "other_window"
                            if row["fact"].get("pipeline_run_id") is not None
                            else "context"
                        ),
                        "data": row["fact"],
                        **(
                            {
                                "population": {
                                    key: self.captures[row["capture"]]
                                    .source_refs[0]
                                    .predicates[key]
                                    for key in ("stage_a", "stage_b")
                                }
                            }
                            if row["fact"]["kind"] == "count"
                            else {}
                        ),
                        "choices": [
                            value["field"] + " " + value["test"]
                            for value in choices.values()
                            if value["fact"] == row["ref"] and value["test"] != "time"
                        ],
                        "times": [
                            value["field"]
                            for value in choices.values()
                            if value["fact"] == row["ref"] and value["test"] == "time"
                        ],
                    }
                    for row in self.data
                ]
            )
        )

    def populations(self, context: dict[str, Any]) -> list[dict[str, Any]]:
        """Expose each reconciliation's own grain and bindings without selecting a cause."""
        from custodian.agent.framework import residual_metrics

        if not context.get("signal", {}).get("metric_name"):
            return []
        # The full fact catalog always remains available. Repeat the population
        # joins only for a possible co-fault, preserving single-cause repair headroom.
        if not (
            residual_metrics(context, list(self.captures.values()))
            - {context["signal"]["metric_name"]}
        ):
            return []
        pipeline = context.get("signal", {}).get("metric_source_ids", {}).get("pipeline_run_id")
        choices = self.scoped_observations(context)
        return [
            {
                "count_fact": row["ref"],
                "population": {
                    key: self.captures[row["capture"]].source_refs[0].predicates[key]
                    for key in ("stage_a", "stage_b")
                },
                "values": {
                    key: value
                    for key, value in row["fact"].items()
                    if key.endswith("_count")
                    or key in ("expected_reconciliation", "reported_window_output")
                },
                "observation_refs": {
                    v["field"]: ref
                    for ref, v in choices.items()
                    if v["fact"] == row["ref"] and v["test"] == "observed"
                },
            }
            for row in self.data
            if row["fact"]["kind"] == "count"
            and row["complete"]
            and row["fact"]["pipeline_run_id"] == pipeline
        ]

    def mapping_comparisons(self, context: dict[str, Any]) -> list[dict[str, Any]]:
        """Pair captured values without choosing a hypothesis or assigning causal weight."""
        from custodian.evidence.mapping import valid_mapping

        choices = self.scoped_observations(context)
        references = {
            (value["fact"], value["field"]): ref
            for ref, value in choices.items()
            if value["test"] == "observed"
        }
        chronology = self.chronologies(context)
        result = []
        for row in self.data:
            fact = row["fact"]
            if fact["kind"] != "mapping" or not row["complete"] or not valid_mapping(fact):
                continue
            changes = [
                item
                for item in self.data
                if item["fact"]["kind"] == "change"
                and item["complete"]
                and not item["fact"]["truncated"]
                and item["owner"] == row["owner"]
                and item["fact"]["artifact_id"] == fact["artifact_id"]
                and utc(item["fact"]["effective_at"]) <= utc(fact["bucket_start"])
            ]
            change = changes[0] if len(changes) == 1 else None
            runs = [
                item
                for item in self.data
                if item["fact"]["kind"] == "run"
                and item["complete"]
                and item["owner"] == row["owner"]
                and item["fact"]["pipeline_run_id"] == fact["pipeline_run_id"]
                and item["fact"]["artifact_id"] == fact["artifact_id"]
                and item["fact"]["output_count"] == fact["total"]
            ]
            run = runs[0] if len(runs) == 1 else None
            change_ref = change["ref"] if change else None
            run_ref = run["ref"] if run else None
            time_ref = next(
                (
                    ref
                    for ref, pair in chronology.items()
                    if pair
                    == {
                        "cause": {"fact": change_ref, "time": "effective_at"},
                        "effect": {"fact": run_ref, "time": "bucket_end"},
                    }
                ),
                None,
            )
            try:
                rules = json.loads(change["fact"]["sanitized_diff"]) if change else {}
            except ValueError:
                rules = {}
            if not isinstance(rules, dict):
                rules = {}
            for source, outputs in sorted(fact["observed_counts"].items()):
                required = fact["expected_mapping"].get(source)
                for destination, count in sorted(outputs.items()):
                    applied = rules.get(source)
                    result.append(
                        {
                            "mapping_fact": row["ref"],
                            "change_fact": change_ref,
                            "run_fact": run_ref,
                            "observation_refs": {
                                "mismatch_count": references.get((row["ref"], "mismatch_count")),
                                "output_count": references.get((run_ref, "output_count")),
                                "sanitized_diff": references.get((change_ref, "sanitized_diff")),
                                "effective_at_before_bucket_end": time_ref,
                            },
                            "source_value": source,
                            "required_destination": required,
                            "applied_rule_destination": applied
                            if isinstance(applied, str)
                            else None,
                            "observed_destination": destination,
                            "count": count,
                            "matches_requirement": destination == required
                            if required is not None
                            else None,
                        }
                    )
        return result

    def record_id(self, row: dict[str, Any]) -> str:
        value = row["fact"].get(IDENTITIES.get(row["fact"]["kind"], ""))
        if not isinstance(value, str):
            raise reject("record_identity_missing")
        return value

    def chronologies(self, context: dict[str, Any]) -> dict[str, dict[str, Any]]:
        """Offer true captured time pairs without assigning mechanisms or causal weight."""
        choices = self.observations(context)
        signal = context.get("signal", {})
        pipeline = signal.get("metric_source_ids", {}).get("pipeline_run_id")
        targets = [
            value
            for value in choices.values()
            if value["test"] == "time"
            and value["field"] == "bucket_end"
            and self.resolve(value["fact"])["fact"].get("pipeline_run_id") == pipeline
            and pipeline is not None
        ]
        if not targets:
            targets = [
                value
                for value in choices.values()
                if value["test"] == "time"
                and value["field"] == "end"
                and self.resolve(value["fact"])["fact"].get("metric_id")
                == signal.get("metric_source_ids", {}).get("metric_id")
            ]
        result: dict[str, dict[str, Any]] = {}
        for cause in choices.values():
            if cause["test"] != "time":
                continue
            cause_row = self.resolve(cause["fact"])
            for effect in targets:
                effect_row = self.resolve(effect["fact"])
                if utc(cause_row["fact"][cause["field"]]) >= utc(
                    effect_row["fact"][effect["field"]]
                ):
                    continue
                result[f"p{len(result)}"] = {
                    "cause": {"fact": cause["fact"], "time": cause["field"]},
                    "effect": {"fact": effect["fact"], "time": effect["field"]},
                }
        return result

    def observations(self, context: dict[str, Any]) -> dict[str, dict[str, Any]]:
        """Enumerate supported mechanical bindings, including opposing metric comparisons."""
        choices: dict[str, dict[str, Any]] = {}
        for row in self.data:
            fact = row["fact"]
            options: list[tuple[str, str]] = []
            kind = fact["kind"]
            if row["owner"] is None:
                continue
            fields = set(EXACT_FIELDS.get(kind, {}))
            if kind in ("count", "run", "quality"):
                fields.update(COUNT_FIELDS)
            options.extend((field, "observed") for field in sorted(fields & fact.keys()))
            if kind == "metric":
                options.extend(
                    ("value", test)
                    for test in (
                        "above_baseline",
                        "below_baseline",
                        "above_threshold",
                        "below_threshold",
                    )
                )
            if kind in ("count", "quality"):
                options.extend((test, test) for test in ("ratio", "delta"))
            for field, test in options:
                try:
                    selected = FactSelection(
                        kind="mechanism",
                        fact=row["ref"],
                        field=field,
                        test=test,
                        relation="context",
                        reason="Mechanical observation binding",
                    )
                    self.claim(selected, context)
                except (DraftRejected, ValidationError):
                    continue
                choices[f"o{len(choices)}"] = {"fact": row["ref"], "field": field, "test": test}
            for field in sorted(
                TIME_FIELDS & fact.keys(),
                key=lambda name: (TIME_FIELD_ORDER.index(name), name),
            ):
                try:
                    operand = self.operand(row, field)
                    if operand["value"] is None:
                        continue
                except DraftRejected:
                    continue
                time_index = sum(1 for item in choices.values() if item["test"] == "time")
                choices[f"t{time_index}"] = {"fact": row["ref"], "field": field, "test": "time"}
        return choices

    def scoped_observations(self, context: dict[str, Any]) -> dict[str, dict[str, Any]]:
        """Retain all facts, offering affected-population bindings for compact claims."""
        pipeline = context.get("signal", {}).get("metric_source_ids", {}).get("pipeline_run_id")
        return {
            ref: choice
            for ref, choice in self.observations(context).items()
            if pipeline is None
            or self.resolve(choice["fact"])["fact"].get("pipeline_run_id") in (None, pipeline)
        }

    def cause_choices(self, context: dict[str, Any]) -> dict[str, dict[str, str]]:
        """Couple a proposed mechanism to its observed field and captured owner, not a verdict."""
        result = {}
        for ref, choice in self.scoped_observations(context).items():
            row = self.resolve(choice["fact"])
            fact, field = row["fact"], choice["field"]
            code = None
            if fact["kind"] == "count" and field in ("filtered_or_unemitted_count", "delta"):
                code = "filtering"
            elif fact["kind"] == "mapping" and field == "mismatch_count":
                code = "mapping"
            elif fact["kind"] == "contract" and field == "mismatch_count":
                code = "contract_mismatch"
            elif fact["kind"] == "quality" and field == "violations":
                code = {"duplicate": "duplication", "contract": "contract_mismatch"}.get(
                    fact["rule_code"]
                )
            elif fact["kind"] == "run" and field == "status":
                code = "dependency_failure"
            elif (
                fact["kind"] == "metric" and fact["name"] == "source_429_rate" and field == "value"
            ):
                code = "throttling"
            if code and row["owner"] and choice["test"] != "time":
                result[f"{code}:{row['owner']}:{ref}"] = {
                    "mechanism": code,
                    "component": row["owner"],
                    "observation": ref,
                }
        return result

    def operand(self, row: dict[str, Any], field: str) -> dict[str, Any]:
        fact = row["fact"]
        if field not in fact or isinstance(fact[field], (dict, list)):
            raise reject("unsupported_operand")
        # Existing verifier operands require an unambiguous identity within the cited capture.
        matches = [
            r
            for r in self.data
            if r["capture"] == row["capture"]
            and self.record_id(r) == self.record_id(row)
            and field in r["fact"]
            and r["observation_key"] == row["observation_key"]
        ]
        if len(matches) != 1:
            raise reject("ambiguous_operand")
        return {
            "record_id": self.record_id(row),
            "observation_key": row["observation_key"],
            "field": field,
            "value": fact[field],
        }

    def claim(self, selected: FactSelection, context: dict[str, Any]) -> dict[str, Any]:
        row = self.resolve(selected.fact)
        fact, field = row["fact"], selected.field
        kind = fact["kind"]
        obj: dict[str, Any] = {
            "record_id": self.record_id(row),
            "field": field,
            "observation_key": row["observation_key"],
        }
        refs = [row["evidence_id"]]
        predicate: str | None
        if selected.test == "precedes":
            other = self.resolve(selected.other_fact)
            if field not in TIME_FIELDS or selected.other_field not in TIME_FIELDS:
                raise reject("unsupported_time_field")
            operands = [self.operand(row, field), self.operand(other, selected.other_field)]
            obj.update(
                value=operands[0]["value"], comparison_value=operands[1]["value"], operands=operands
            )
            refs.append(other["evidence_id"])
            predicate = "precedes"
        else:
            if selected.other_fact is not None or selected.other_field is not None:
                raise reject("unexpected_secondary_reference")
            if selected.test in (
                "above_baseline",
                "below_baseline",
                "above_threshold",
                "below_threshold",
            ):
                signal = context.get("signal", {})
                if kind != "metric" or field not in ("value", fact.get("name")):
                    raise reject("unbound_metric_baseline")
                if selected.test.endswith("baseline"):
                    if fact.get("metric_id") != signal.get("metric_source_ids", {}).get(
                        "metric_id"
                    ):
                        raise reject("unbound_metric_baseline")
                    baseline = context.get("diagnostic_baseline", signal.get("baseline"))
                else:
                    thresholds = context.get("diagnostic_thresholds", signal.get("thresholds", {}))
                    baseline = thresholds.get(THRESHOLD_FIELDS.get(fact["name"]))
                if isinstance(baseline, bool) or baseline is None:
                    raise reject("missing_metric_baseline")
                try:
                    baseline = float(baseline)
                except (ValueError, TypeError):
                    raise reject("missing_metric_baseline") from None
                if not math.isfinite(baseline):
                    raise reject("missing_metric_baseline")
                obj.update(value=fact["value"], comparison_value=baseline)
                if fact["denominator"] is not None:
                    obj["operands"] = [self.operand(row, f) for f in ("numerator", "denominator")]
                predicate = "metric_gt" if selected.test.startswith("above") else "metric_lt"
            elif selected.test in ("ratio", "delta"):
                if kind not in ("count", "quality") or field != selected.test:
                    raise reject("unsupported_arithmetic")
                fields = (
                    ("violations", "total")
                    if kind == "quality"
                    else ("downstream_count", "upstream_count")
                )
                operands = [self.operand(row, f) for f in fields]
                left, right = (item["value"] for item in operands)
                if (
                    type(left) not in (int, float)
                    or type(right) not in (int, float)
                    or (selected.test == "ratio" and right == 0)
                ):
                    raise reject("unavailable_arithmetic")
                obj.update(
                    value=left / right if selected.test == "ratio" else left - right,
                    operands=operands,
                )
                predicate = "count_" + selected.test
            else:
                predicate = EXACT_FIELDS.get(kind, {}).get(field)
                if (
                    predicate is None
                    and kind in ("count", "run", "quality")
                    and field in COUNT_FIELDS
                    and field in fact
                ):
                    predicate = "count_equal"
                if predicate is None or field not in fact or isinstance(fact[field], (list, dict)):
                    raise reject("unsupported_observation")
                obj["value"] = fact[field]
        return Claim.model_validate(
            {
                "kind": selected.kind,
                "subject": row["owner"],
                "predicate": predicate,
                "object": obj,
                "relation": selected.relation,
                "evidence_ids": list(dict.fromkeys(refs)),
                "statement": selected.reason,
            }
        ).model_dump(mode="json")


def translate(proposal: DiagnosticProposal, catalog: FactCatalog, context: dict[str, Any]) -> Draft:
    choices = catalog.observations(context)
    candidates = []
    proposals = (
        [proposal.hypotheses.leading, proposal.hypotheses.rival]
        if proposal.hypotheses is not None
        else []
    )
    if proposal.hypotheses is not None and proposal.hypotheses.coexisting is not None:
        proposals.append(proposal.hypotheses.coexisting)
    for index, proposed in enumerate(proposals):
        side = ("leading", "rival", "coexisting")[index]
        origin = catalog.resolve(proposed.origin)
        claims, selected_facts = [], set()
        for kind, selections in proposed.claims.model_dump().items():
            for selection_index, selected in enumerate(selections):
                path: list[str | int] = [
                    "hypotheses",
                    side,
                    "claims",
                    kind,
                    selection_index,
                ]
                if kind == "temporal":
                    cause, effect = selected["cause"], selected["effect"]
                    for time_side, ref in (("cause", cause), ("effect", effect)):
                        if (
                            dict(fact=ref["fact"], field=ref["time"], test="time")
                            not in choices.values()
                        ):
                            raise reject("explicit_time_pair_required", [*path, time_side])
                    values = dict(
                        fact=cause["fact"],
                        field=cause["time"],
                        test="precedes",
                        other_fact=effect["fact"],
                        other_field=effect["time"],
                    )
                else:
                    matches = [
                        value
                        for value in choices.values()
                        if value["fact"] == selected["fact"]
                        and value["test"] != "time"
                        and value["field"] + " " + value["test"] == selected["observation"]
                    ]
                    if len(matches) != 1:
                        raise reject("unknown_observation_reference", [*path, "observation"])
                    values = dict(matches[0])
                selected_facts.add(values["fact"])
                values.update(kind=kind, relation=selected["relation"], reason=selected["reason"])
                claims.append(catalog.claim(FactSelection.model_validate(values), context))
        if origin["owner"] is None or proposed.origin not in selected_facts:
            raise reject(
                "unbound_causal_origin",
                ["hypotheses", side, "origin"],
            )
        symptom_id = None
        if side == "coexisting":
            symptoms = {
                str(claim["object"]["record_id"])
                for claim in claims
                if claim["kind"] == "symptom"
                and claim["predicate"] in ("metric_gt", "metric_lt")
                and claim["relation"] == "supports"
            }
            if len(symptoms) != 1:
                raise reject("coexisting_symptom_required", ["hypotheses", side, "claims"])
            symptom_id = symptoms.pop()
        candidates.append(
            {
                "candidate_key": f"h{index + 1}",
                "component_id": origin["owner"],
                "mechanism_code": proposed.mechanism,
                "statement": proposed.reason,
                "status": proposed.status,
                "missing_items": proposed.missing,
                "claims": claims,
                "symptom_metric_id": symptom_id,
            }
        )
    edges = []
    if len(set(proposal.depends_on_edges)) != len(proposal.depends_on_edges):
        raise reject("ambiguous_dependency_reference")
    for reference in proposal.depends_on_edges:
        row = catalog.resolve(reference)
        fact = row["fact"]
        if fact["kind"] != "edge":
            raise reject("unsupported_dependency_reference")
        edges.append(
            {
                "from_component": fact["upstream_id"],
                "to_component": fact["downstream_id"],
                "relation": "depends_on",
                "evidence_ids": [row["evidence_id"]],
            }
        )
    try:
        return Draft.model_validate(
            {
                "schema_version": "draft-2",
                "outcome": proposal.outcome,
                "summary": proposal.summary,
                "candidates": candidates,
                "causal_edges": edges,
                "missing_evidence": proposal.missing_evidence,
                "limitations": proposal.limitations,
            }
        )
    except ValidationError as error:
        from custodian.agent.contracts import schema_issues

        raise DraftRejected(schema_issues(error)) from None
