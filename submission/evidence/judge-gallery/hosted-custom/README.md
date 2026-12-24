# Hosted custom access denial

**Retained genuine execution. Static sanitized reading copy.** Viewing this page and its linked JSON/trace files requires no credentials and consumes zero provider operations.

[Back to the three-case reading room](../README.md) · [Machine-readable report](report.json) · [Full recorded evidence, hypotheses and trace](trace.json) · [Payload checksums](checksums.json)

## Result

| Field | Recorded value |
| --- | --- |
| Outcome | Diagnosed |
| Host evidence strength | 100/100, uncalibrated heuristic |
| Environment | Railway hosted imported snapshot investigation |
| Execution started, UTC | 2026-12-23 20:26:20.125645+00:00 |
| Recorded provider/model | Groq / `openai/gpt-oss-120b` |
| Operations / tools | 2 / 3 |
| Reported total tokens | 5,517 |
| Job elapsed | 61.814 seconds |

The score measures the recorded host evidence gates. Independent diagnostic accuracy and statistical calibration remain unmeasured. The original terminal result has been preserved.

## Diagnosis and causal chain

The host selected `collector/node-b` with an instrumented bound precondition failure, `permission`. Required `read_access` was `true` and the captured actual value was `false`. Execution `r2` failed, and the captured downstream execution was blocked by `r2`.

```mermaid
flowchart LR
  A[Required read_access true, actual false] --> B[collector/node-b r2 fails, 43 inputs to 0 outputs]
  B --> C[report/node-m r3 blocked]
```

## Captured evidence

| Observation | Recorded fact | Reference |
| --- | --- | --- |
| Required versus actual | `read_access` true versus false | `requirements.json#/facts/1`, `observations.json#/facts/1` |
| Failed check | `c2`, 43 of 43 inspected records failed | `records.json#/checks/1` |
| Successful baseline | `r1`, collector/node-b, 43 inputs and 43 outputs | `records.json#/executions/0` |
| Current failure | `r2`, collector/node-b, 43 inputs, 0 outputs, 43 rejected | `records.json#/executions/1` |
| Observed downstream effect | `r3`, report/node-m, blocked by `r2`, 0 outputs | `records.json#/executions/2` |
| Independent unaffected control | `r4` succeeded with 43 inputs and 43 outputs | `records.json#/executions/3` |
| Rival discrimination | Availability check `c3` passed in the affected execution | `records.json#/checks/2` |
| Time-valid dependency | Producer feeds the affected downstream component | `records.json#/dependencies/0` |

## Hypotheses and host decision

| Hypothesis | Host assessment |
| --- | --- |
| permission precondition failure at collector/node-b | Selected after typed operand, baseline, chronology, dependency, downstream-effect and control checks |
| Service unavailability | Passing availability check contradicts this rival within the captured scope |

The full trace retains retrieved record payloads, file and response hashes, public model proposals, translated comparisons, immutable host assessment and provider usage. Inspect `recorded_execution.tools`, `model_outputs`, `translations` and `report.causal_assessment`.

## Scope and uncertainty

The original source observations are supplied synthetic snapshots dated 22 December. Genuine provider execution occurred on the hosted service on 23 December. Supplied provenance is independently unauthenticated. Qualification covers the instrumented bound-precondition contract. Deeper infrastructure causes and direct cloud integration remain unqualified.

## Original limitations

- Owner-supplied provenance is unverified independently.
- Only instrumented bound precondition failures are qualified.
- Arbitrary code behavior and deeper root causes require more evidence.
- Cloud-export telemetry does not establish direct cloud integration.
- Confidence is an uncalibrated host evidence-strength heuristic.
- Read-only advisory analysis ends at human review. No changes applied.
- Only checks present in the snapshot are considered.

## Provenance and reproduction

UUIDs are consistently pseudonymized per case. Credentials, private account/scope/session identifiers, emails and network/local-user paths are removed. Original hashes identify original private bytes, which remain unchanged. Sanitized public bytes are checked by the parent SHA256SUMS manifest. Pseudonymized native captures are projections rather than canonical runtime imports.

Use the public sample format and pinned setup linked from the [main README](../../../../README.md) for a new local run. Local mock and deterministic examples have separate labels. New model execution may vary and needs safe provider admission. Reviewing this retained record performs no rerun.
