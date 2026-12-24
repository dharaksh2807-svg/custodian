# Genuine investigation packages for human review

These are sanitized, selective projections of retained genuine provider-backed investigations against synthetic or owner-supplied evidence, from frozen application commit [2d9fc04](https://github.com/dharaksh2807-svg/custodian/tree/2d9fc04d1d7c6b395a208b7a030c0b3f41d58358). Each case has a machine-readable report, a human-readable report and a recorded event/tool/provider metadata trace. Reports preserve the recorded model proposal where available, host assessment, alternatives, missing evidence and limitations. Model prose is not independently verified merely because it is reproduced here.

These are Level 1 diagnostic packages for human review, not Level 2 remediation approval or execution functionality. Raw source records, tool responses, trace payloads, argument values, credentials and operational IDs are omitted. The trace is a metadata projection, not a full verbatim reasoning transcript. Some native reports identify evidence by removed IDs, so independent reconstruction from these public projections is limited. Original private records remain unchanged. Each JSON includes the SHA-256 of its original private source; that digest does not authenticate the altered projection and an external reader cannot verify it without the original. [SHA-256 manifest](SHA256SUMS) checks the public copies.

[Latest targeted native qualification and three agent-blinded holdouts](targeted-final/README.md) include new reports, traces, grades and reconciled usage.

## Case index

| Genuine case | JSON report | Human report | Event and tool trace |
| --- | --- | --- | --- |
| Retained T01: selected later host assessment; original abstention 65/100 | [JSON](retained-t01/report.json) | [Report](retained-t01/report.md) | [Trace](retained-t01/trace.json) |
| Retained T02: selected host assessment | [JSON](retained-t02/report.json) | [Report](retained-t02/report.md) | [Trace](retained-t02/trace.json) |
| Hosted default sample: selected diagnosis | [JSON](production-sample/report.json) | [Report](production-sample/report.md) | [Trace](production-sample/trace.json) |
| Hosted custom: selected diagnosis | [JSON](hosted-custom/report.json) | [Report](hosted-custom/report.md) | [Trace](hosted-custom/trace.json) |
| Hosted custom: provider failure | [JSON](production-custom-failed/report.json) | [Report](production-custom-failed/report.md) | [Trace](production-custom-failed/trace.json) |
| Final hosted native: inconclusive 0/100 | [JSON](native-final/report.json) | [Report](native-final/report.md) | [Trace](native-final/trace.json) |
| Local imported investigation: selected diagnosis | [JSON](local-import/report.json) | [Report](local-import/report.md) | [Trace](local-import/trace.json) |

Scores are uncalibrated host heuristics, not accuracy measurements. The sample/custom input provenance was supplied by the owner and was not independently verified. The later three-case agent-blinded holdout results are linked above. External independent testing remains pending. See the [qualification report](../../docs/PHASE_09D_ACCEPTANCE_REPORT.md) and [usage declaration](../../docs/LEVEL1_USAGE.md) for scope, failures and measured usage.
