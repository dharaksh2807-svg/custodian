# retained-t02

Retained genuine T02; selected host assessment. Earlier and original records remain unchanged.

This is a sanitized, selective projection of a genuine retained report. Source hashes identify the private originals; they are not hashes of these edited files. Confidence is an uncalibrated heuristic.

## Outcome and reasoning

Outcome: diagnosed; termination: not recorded

### Root Cause

```json
{
  "component_id": "source_api",
  "mechanism_code": "contract_mismatch",
  "statement": "source_api has observed support for contract_mismatch. Causal explanation is inferred."
}
```

### Alternatives

```json
[
  {
    "statement": "Complete matched controls contradict duplication at contract_validate.",
    "status": "contradicted"
  }
]
```

### Confidence

```json
{
  "score": 100,
  "band": "high",
  "kind": "heuristic",
  "breakdown": {
    "selection": "supported_candidate",
    "candidates": [
      {
        "key": "h1",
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
      },
      {
        "key": "h2",
        "raw": 20,
        "band": "low",
        "caps": [
          {
            "reason": "mechanism_missing",
            "maximum": 49
          },
          {
            "reason": "incomplete_coverage",
            "maximum": 69
          },
          {
            "reason": "negative_control_missing",
            "maximum": 69
          },
          {
            "reason": "decisive_contradiction",
            "maximum": 0
          }
        ],
        "score": 0,
        "missing": [
          "mechanism",
          "time"
        ],
        "eligible": false,
        "disqualified": true,
        "contributions": [
          [
            "M",
            0
          ],
          [
            "T",
            0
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
            -30
          ]
        ],
        "blocking_gates": [
          "below_threshold",
          "decisive_contradiction",
          "incomplete_coverage",
          "mechanism_missing",
          "negative_control_missing",
          "time_missing"
        ],
        "policy_version": "confidence-h2-v1"
      }
    ]
  },
  "explanation": "Host-qualified evidence-strength heuristic. Statistical calibration is unestablished."
}
```

### Missing Evidence

```json
[]
```

### Limitations

```json
[
  "Proposed model prose remains unverified. Causal explanation is inferred.",
  "Captured hashes establish integrity of sanitized observations.",
  "Unsupported mechanisms and ambiguous operands require abstention.",
  "Incomplete negative controls require abstention.",
  "Event-level exclusion membership is unverified without matched event samples."
]
```

### Usage

```json
{
  "provider_mode": "live",
  "model_id": "openai/gpt-oss-120b",
  "prompt_version": "investigation-v21",
  "requests": 1,
  "tool_calls": 8,
  "input_tokens": 4931,
  "output_tokens": 1103,
  "time_ms": 3236
}
```

The accompanying trace lists recorded event sequence, tool metadata and provider operation statuses. It omits raw payloads and tool responses.
