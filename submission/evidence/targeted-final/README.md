# Targeted Level 1 qualification, 24 December 2026

Runtime source is [f2f09c3](https://github.com/dharaksh2807-svg/custodian/commit/f2f09c3626aa8405ec946d02b7488eee4ccca7f8). These sanitized projections preserve genuine provider outputs, host decisions, uncertainty, source captures and tool traces. UUIDs are consistently pseudonymized within each case. Credential/account/scope identifiers and network/local-user paths are removed. Private originals remain unchanged. Source hashes identify the originals. [Public checksums](../SHA256SUMS) verify the edited copies.

## Native investigation

A new local LogiFlow incident led to investigation `b607ab46-4ff1-4f88-b88b-f1f8b1f137d6`. Groq `openai/gpt-oss-120b` used one generation, six read-only tools and 4,853 tokens in 4.491 seconds. The host selected filtering at `normalize_transform` at 100/100 heuristic evidence strength. The newly processed source signal window uses the simulator's logical clock, 21 December 18:52:30–18:53:00 UTC. Execution occurred on 24 December. The previous hosted native failure remains preserved separately.

[JSON report](native/report.json) · [Human-readable report](native/report.md) · [Source, tool and model trace](native/trace.json) · [Three healthy restored source windows](source-restored.json)

## Agent-blinded holdouts

Three inputs were frozen before execution, with an answer-key digest registered in [registration.json](registration.json). Random component names, source attributes, populations and check kinds vary from development inputs. The frozen key labeled two cases diagnosable and one insufficient. Post-run source audit invalidated the first diagnosis expectation because its failed check and only rival have the same mechanism kind. The original key and all three results remain published. Only the incident files were mounted into the agent's input root. The answer key and grading script stayed outside runtime mounts. Grading happened after all three terminal results.

| Case | Actual host outcome | Correct under frozen key | Operations / tools / tokens |
| --- | --- | --- | --- |
| case-1 | inconclusive | no | 2 / 2 / 5,281 |
| case-2 | diagnosed | yes | 2 / 2 / 5,551 |
| case-3 | inconclusive | yes | 2 / 2 / 5,511 |

Frozen-key agreement is 2/3 (66.7%). Case-1 is unscorable for diagnostic accuracy because the generator omitted a distinct-mechanism rival while expecting a diagnosis. Its abstention is defensible under the existing evidence requirements. The two audited valid cases both met their expectations, comprising one correct diagnosis and one correct insufficient-evidence abstention. This post-run audit limits interpretation of the frozen-key score and prevents a reliable diagnostic-accuracy or recall estimate. The cases were generated and run by the same developer agent using a frozen protocol. External evaluator independence remains unestablished. All cases use the supported typed bound-precondition family, which limits generalization.

[Machine-readable grades and limitations](evaluation.json)

| Case | JSON | Human report | Source, model and tool trace |
| --- | --- | --- | --- |
| case-1 | [JSON](case-1/report.json) | [Report](case-1/report.md) | [Trace](case-1/trace.json) |
| case-2 | [JSON](case-2/report.json) | [Report](case-2/report.md) | [Trace](case-2/trace.json) |
| case-3 | [JSON](case-3/report.json) | [Report](case-3/report.md) | [Trace](case-3/trace.json) |

## Scope and usage

All seven runtime checks passed in [CI 51570133696](https://github.com/dharaksh2807-svg/custodian/actions/runs/51570133696).

This task used 7 new external operations, 12 tools and 21,196 measured tokens. Protected-demo spending is zero. [Usage and conservative reconciliation](usage.json) includes prior unattributed usage and hosted reservations.

Qualification remains PARTIAL overall. Hosted native acceptance, broad unfamiliar-mechanism coverage, external independent testing and dependable public Gemini availability remain open. Repair behavior passes deterministic regressions. The fresh native response succeeded on its first generation. Level 1 packages support read-only diagnosis and human review. Level 2 remediation remains outside this release.
