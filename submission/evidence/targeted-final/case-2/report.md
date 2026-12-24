# case-2 investigation report

Genuine Groq execution on pre-registered synthetic holdout input.

## Result

Host outcome is **diagnosed** with **100/100** uncalibrated evidence-strength confidence.

The selected component is `stage/2f8fe1`. The reported mechanism is `bound_precondition_failure`.

The bound precondition expected `true` and observed `false`.

## Frozen evaluation key

The frozen key expected `diagnosed`. Agreement with that key is yes.

This case met the audited expected outcome.

## Recorded limitations

- Owner-supplied provenance is unverified independently.
- Only instrumented bound precondition failures are qualified.
- Arbitrary code behavior and deeper root causes require more evidence.
- Cloud-export telemetry does not establish direct cloud integration.
- Confidence is an uncalibrated host evidence-strength heuristic.
- Read-only advisory analysis ends at human review. No changes applied.
- Evidence limited to a single stage component and its checks.

## Recorded model proposal

The configuration check c2 required policy_bb269f to be true but the observed fact is false, causing the stage execution r2 to fail and downstream sink to receive no records. The failure is attributed to a configuration mechanism.

This public proposal remains subject to the host result above.

## Measured usage

```json
{
  "model_id": "openai/gpt-oss-120b",
  "latency_ms": 119501,
  "tool_count": 2,
  "input_tokens": 4931,
  "total_tokens": 5551,
  "output_tokens": 620,
  "request_count": 2
}
```

## Evidence and provenance

[Structured report](report.json) · [Source captures, model output and tool trace](trace.json)

UUIDs consistently pseudonymized within this case. Credential/account/scope identifiers and network/local-user paths removed. Source digests identify private originals and do not describe edited public bytes. Public exports require the declared projection wrapper.
