# production-sample

Genuine hosted default sample, Gemini. Synthetic supplied evidence; provenance is owner-supplied.

This is a sanitized, selective projection of a genuine retained report. Source hashes identify the private originals; they are not hashes of these edited files. Confidence is an uncalibrated heuristic.

## Outcome and reasoning

Outcome: diagnosed; termination: evidence_verified

### Root Cause

```json
{
  "key": "candidate_0",
  "expected": 3,
  "observed": 1,
  "attribute": "replica_quorum",
  "component": "warehouse/loader",
  "mechanism": "bound_precondition_failure",
  "predicate": "equal",
  "check_kind": "configuration",
  "effective_at": "2026-12-22T07:59:00+00:00",
  "evidence_ref": "records.json#/checks/1",
  "check_expected": 3,
  "check_observed": 1,
  "source_authority": "read_only_snapshot",
  "source_effective_at": "2026-12-22T07:59:00+00:00",
  "observed_failure_component": "warehouse/loader"
}
```

### Model Proposal

```json
{
  "cause": "records.json#/checks/1",
  "claims": [
    {
      "field": "observed",
      "record": "records.json#/checks/1",
      "relation": "supports"
    },
    {
      "field": "observed",
      "record": "records.json#/checks/2",
      "relation": "contradicts"
    },
    {
      "field": "observed",
      "record": "records.json#/checks/1",
      "relation": "context"
    },
    {
      "field": "observed",
      "record": "records.json#/checks/2",
      "relation": "context"
    },
    {
      "field": "observed",
      "record": "records.json#/checks/0",
      "relation": "context"
    }
  ],
  "outcome": "candidate",
  "summary": "warehouse/loader execution r2 failed configuration check c2 because actual replica_quorum (1) did not match required replica_quorum (3). Prior execution r1 passed with replica_quorum 3, and availability check c3 in r2 passed with service_reachable true. Downstream analytics/orders (r3) was blocked by r2.",
  "mechanism": "configuration",
  "comparisons": [
    {
      "check": "records.json#/checks/1",
      "actual": "observations.json#/facts/1",
      "required": "requirements.json#/facts/1",
      "predicate": "equal"
    },
    {
      "check": "records.json#/checks/2",
      "actual": "observations.json#/facts/2",
      "required": "requirements.json#/facts/2",
      "predicate": "equal"
    }
  ],
  "limitations": [
    "Source logs.json was flagged for possible prompt injection and excluded from causal reasoning."
  ],
  "alternatives": [
    "records.json#/checks/2"
  ],
  "root_component": "warehouse/loader",
  "missing_evidence": []
}
```

### Causal Assessment

```json
[
  {
    "state": "verified",
    "source": "records.json",
    "operands": {
      "check": "c2",
      "effect": [
        "r3"
      ],
      "rivals": [
        "c3"
      ],
      "control": [
        "r4"
      ],
      "baseline": [
        "r1"
      ],
      "execution": "r2"
    },
    "predicate": "bound_failed_precondition",
    "candidate_key": "candidate_0"
  }
]
```

### Mechanism Comparisons

```json
[
  {
    "check": "records.json#/checks/1",
    "state": "verified",
    "actual": {
      "ref": "observations.json#/facts/1",
      "value": 1
    },
    "required": {
      "ref": "requirements.json#/facts/1",
      "value": 3
    },
    "attribute": "replica_quorum",
    "component": "warehouse/loader",
    "predicate": "equal",
    "satisfied": false,
    "source_effective_at": "2026-12-22T07:59:00+00:00",
    "observed_failure_component": "warehouse/loader"
  },
  {
    "check": "records.json#/checks/2",
    "state": "verified",
    "actual": {
      "ref": "observations.json#/facts/2",
      "value": true
    },
    "required": {
      "ref": "requirements.json#/facts/2",
      "value": true
    },
    "attribute": "service_reachable",
    "component": "warehouse/loader",
    "predicate": "equal",
    "satisfied": true,
    "source_effective_at": "2026-12-22T07:59:00+00:00",
    "observed_failure_component": "warehouse/loader"
  }
]
```

### Alternatives

```json
[
  "records.json#/checks/2"
]
```

### Confidence

```json
{
  "kind": "uncalibrated_heuristic",
  "score": 100,
  "breakdown": {
    "kind": "heuristic",
    "selection": "supported_candidate",
    "candidates": [
      {
        "key": "candidate_0",
        "raw": 100,
        "band": "high",
        "caps": [],
        "score": 100,
        "missing": [],
        "eligible": true,
        "disqualified": false,
        "contributions": [
          [
            "M",
            30
          ],
          [
            "T",
            20
          ],
          [
            "D",
            15
          ],
          [
            "S",
            20
          ],
          [
            "A",
            15
          ],
          [
            "C",
            0
          ],
          [
            "U",
            0
          ]
        ],
        "blocking_gates": [],
        "policy_version": "confidence-h2-v1"
      }
    ],
    "scoring_policy": {
      "margin": 15,
      "version": "confidence-h2-v1",
      "high_band": 80,
      "threshold": 70,
      "medium_band": 60,
      "mechanism_cap": 49,
      "incomplete_cap": 69,
      "missing_penalty": 15,
      "temporal_weight": 20,
      "mechanism_weight": 30,
      "dependency_weight": 15,
      "alternative_weight": 15,
      "corroboration_weight": 20,
      "contradiction_penalty": 25
    }
  }
}
```

### Missing Evidence

```json
[]
```

### Limitations

```json
[
  "Owner-supplied provenance is unverified independently.",
  "Only instrumented bound precondition failures are qualified.",
  "Arbitrary code behavior and deeper root causes require more evidence.",
  "Cloud-export telemetry does not establish direct cloud integration.",
  "Confidence is an uncalibrated host evidence-strength heuristic.",
  "Read-only advisory analysis ends at human review. No changes applied.",
  "Source logs.json was flagged for possible prompt injection and excluded from causal reasoning."
]
```

### Usage

```json
{
  "model_id": "gemini-helium",
  "latency_ms": 30902,
  "tool_count": 4,
  "input_tokens": 5797,
  "total_tokens": 6348,
  "output_tokens": 495,
  "request_count": 2
}
```

The accompanying trace lists recorded event sequence, tool metadata and provider operation statuses. It omits raw payloads and tool responses.
