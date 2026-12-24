# Local native filtering

**Retained genuine execution. Static sanitized reading copy.** Viewing this page and its linked JSON/trace files requires no credentials and consumes zero provider operations.

[Back to the three-case reading room](../README.md) · [Machine-readable report](report.json) · [Full recorded evidence, hypotheses and trace](trace.json) · [Payload checksums](checksums.json)

## Result

| Field | Recorded value |
| --- | --- |
| Outcome | Diagnosed |
| Host evidence strength | 100/100, uncalibrated heuristic |
| Environment | Local LogiFlow native investigation |
| Execution started, UTC | 2026-12-24 10:54:39.634552+00:00 |
| Recorded provider/model | Groq / `openai/gpt-oss-120b` |
| Operations / tools | 1 / 6 |
| Reported total tokens | 4,853 |
| Job elapsed | 4.491 seconds |

The score measures the recorded host evidence gates. Independent diagnostic accuracy and statistical calibration remain unmeasured. The original terminal result has been preserved.

## Diagnosis and causal chain

The host selected `normalize_transform` with the filtering mechanism. The captured v2 artifact excludes `delivered` status records. Eligible input stayed at 90 events while normalized output fell to 60. The downstream completeness ratio became 60/90. The causal explanation remains an inference qualified by the captured mechanism, timing, dependency and controls.

```mermaid
flowchart LR
  A[Applied v2 exclusion predicate] --> B[normalize_transform outputs 60 of 90]
  B --> C[tracking_mart completeness 60 of 90]
```

## Captured evidence

| Observation | Recorded fact | Source in full trace |
| --- | --- | --- |
| Prior applied run | 90 inputs, 90 outputs, previous artifact | `evidence`, `get_pipeline_runs` |
| Affected runs | 90 inputs, 60 outputs, v2 artifact | `evidence`, `get_pipeline_runs` |
| Reconciliation | Delta −30, filtered or unemitted count 30, rejected 0, duplicates 0 | `evidence`, `compare_counts` |
| Downstream symptom | Completeness ratio 0.6666666666666666 with explicit 60/90 operands | `evidence`, `get_metrics` |
| Applied change | `WHERE r.payload->>'status' <> 'delivered'` | `evidence`, `get_changes` |
| Rival controls | Contract violations 0/90, duplicate violations 0/90 | `evidence`, `get_quality` |

## Hypotheses and host decision

| Hypothesis | Host assessment |
| --- | --- |
| Filtering at the transform | Supported candidate selected after independent causal verification |
| Contract mismatch at the validator | Contradicted by complete matched controls |

The full trace retains the model reference proposal, deterministic translation, evidence captures, claim verification, causal assessment, alternatives and provider ledger. Inspect `recorded_execution.model_diagnostics`, `draft` and `verification`.

## Scope and uncertainty

Execution occurred on 24 December against logical source windows on 21 December, with fresh physical processing. This is a local synthetic LogiFlow native run. The hosted native qualification remains open. Event-level exclusion membership is unverified without matched raw payload samples.

## Original limitations

- Proposed model prose remains unverified. Causal explanation is inferred.
- Captured hashes establish integrity of sanitized observations.
- Unsupported mechanisms and ambiguous operands require abstention.
- Incomplete negative controls require abstention.
- Event-level exclusion membership is unverified without matched event samples.

## Provenance and reproduction

UUIDs are consistently pseudonymized per case. Credentials, private account/scope/session identifiers, emails and network/local-user paths are removed. Original hashes identify original private bytes, which remain unchanged. Sanitized public bytes are checked by the parent SHA256SUMS manifest. Pseudonymized native captures are projections rather than canonical runtime imports.

Use the public sample format and pinned setup linked from the [main README](../../../../README.md) for a new local run. Local mock and deterministic examples have separate labels. New model execution may vary and needs safe provider admission. Reviewing this retained record performs no rerun.
