# case-1 investigation report

Genuine Groq execution on pre-registered synthetic holdout input.

## Result

Host outcome is **inconclusive** with **0/100** uncalibrated evidence-strength confidence.

The host abstained from selecting a cause.

## Frozen evaluation key

The frozen key expected `diagnosed`. Agreement with that key is no.

Frozen key expected a diagnosis, but generator assigned the failed check and its only rival the same kind. The required distinct-mechanism rival is absent. This case is unscorable as a diagnostic-accuracy case.

## Missing evidence

- requirements.json#/facts/1
- observations.json#/facts/1
- alternative_unchecked
- below_threshold

## Recorded limitations

- Owner-supplied provenance is unverified independently.
- Only instrumented bound precondition failures are qualified.
- Arbitrary code behavior and deeper root causes require more evidence.
- Cloud-export telemetry does not establish direct cloud integration.
- Confidence is an uncalibrated host evidence-strength heuristic.
- Read-only advisory analysis ends at human review. No changes applied.
- Missing required fact values for the failed check
- No alternative passing mechanism identified within the same execution scope
- Insufficient context to bind root component

## Recorded model proposal

Insufficient evidence to identify a definitive cause for the failure. The available checks show a failed availability check (c2) but lack supporting required facts or alternative mechanisms to confirm causality.

This public proposal remains subject to the host result above.

## Measured usage

```json
{
  "model_id": "openai/gpt-oss-120b",
  "latency_ms": 107831,
  "tool_count": 2,
  "input_tokens": 4896,
  "total_tokens": 5281,
  "output_tokens": 385,
  "request_count": 2
}
```

## Evidence and provenance

[Structured report](report.json) · [Source captures, model output and tool trace](trace.json)

UUIDs consistently pseudonymized within this case. Credential/account/scope identifiers and network/local-user paths removed. Source digests identify private originals and do not describe edited public bytes. Public exports require the declared projection wrapper.
