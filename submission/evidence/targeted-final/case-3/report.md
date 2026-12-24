# case-3 investigation report

Genuine Groq execution on pre-registered synthetic holdout input.

## Result

Host outcome is **inconclusive** with **0/100** uncalibrated evidence-strength confidence.

The host abstained from selecting a cause.

## Frozen evaluation key

The frozen key expected `inconclusive`. Agreement with that key is yes.

This case met the audited expected outcome.

## Missing evidence

- below_threshold
- negative_control_missing

## Recorded limitations

- Owner-supplied provenance is unverified independently.
- Only instrumented bound precondition failures are qualified.
- Arbitrary code behavior and deeper root causes require more evidence.
- Cloud-export telemetry does not establish direct cloud integration.
- Confidence is an uncalibrated host evidence-strength heuristic.
- Read-only advisory analysis ends at human review. No changes applied.
- Only one execution (r2) examined; earlier execution r1 not considered for alternatives.

## Recorded model proposal

The configuration check c2 for attribute policy_245474 failed (actual false vs required true) during execution r2, causing the stage to reject output. An alternative availability check c3 passed, indicating the failure is due to configuration rather than service reachability.

This public proposal remains subject to the host result above.

## Measured usage

```json
{
  "model_id": "openai/gpt-oss-120b",
  "latency_ms": 118793,
  "tool_count": 2,
  "input_tokens": 4844,
  "total_tokens": 5511,
  "output_tokens": 667,
  "request_count": 2
}
```

## Evidence and provenance

[Structured report](report.json) · [Source captures, model output and tool trace](trace.json)

UUIDs consistently pseudonymized within this case. Credential/account/scope identifiers and network/local-user paths removed. Source digests identify private originals and do not describe edited public bytes. Public exports require the declared projection wrapper.
