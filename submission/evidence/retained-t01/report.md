# retained-t01

Retained genuine T01; selected retrospective host assessment. Original terminal assessment abstained at 65/100.

This is a sanitized, selective projection of a genuine retained report. Source hashes identify the private originals; they are not hashes of these edited files. Confidence is an uncalibrated heuristic.

## Outcome and reasoning

Outcome: diagnosed; termination: not recorded

### Root Cause

```json
{
  "component_id": "normalize_transform",
  "mechanism_code": "filtering",
  "statement": "normalize_transform has observed support for filtering. Causal explanation is inferred."
}
```

### Alternatives

```json
[
  {
    "statement": "Complete matched controls contradict contract_mismatch at contract_validate.",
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
        "key": "filtering_transform",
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
        "key": "contract_rejections",
        "raw": 20,
        "band": "low",
        "caps": [
          {
            "reason": "mechanism_missing",
            "maximum": 49
          },
          {
            "reason": "symptom_missing",
            "maximum": 49
          },
          {
            "reason": "incomplete_coverage",
            "maximum": 69
          },
          {
            "reason": "decisive_contradiction",
            "maximum": 0
          }
        ],
        "score": 0,
        "missing": [
          "affected_output",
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
          "affected_output_missing",
          "below_threshold",
          "decisive_contradiction",
          "incomplete_coverage",
          "mechanism_missing",
          "symptom_missing",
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
  "model_id": "gemini-helium",
  "prompt_version": "investigation-v13",
  "requests": 3,
  "tool_calls": 6,
  "input_tokens": 6940,
  "output_tokens": 1924,
  "time_ms": 26186
}
```

The accompanying trace lists recorded event sequence, tool metadata and provider operation statuses. It omits raw payloads and tool responses.
