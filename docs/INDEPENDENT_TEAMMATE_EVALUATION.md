# Two-teammate Level 1 evaluation handover

Each teammate independently authors two unfamiliar synthetic incidents. Teammate A supplies one diagnosable case and one healthy control. Teammate B supplies one diagnosable case with a different causal arrangement and one insufficient-evidence control. This four-case starting set fits the existing six-import global daily limit and two-job session limit when capacity permits. Provider quotas and protected reserves can close admission earlier.

## Clean installation

Use a fresh clone of the submitted commit on each teammate's machine with Docker Compose and Python 3 installed. Run `python3 scripts/setup_local.py`, open `http://127.0.0.1:8000`, and record commit, OS, setup duration, readiness and three complete source windows. Preserve volumes and credentials. The initial local setup uses the configured provider mode. Provider-backed hosted evaluation uses the deployed dashboard with server-held credentials.

## Independently author inputs

Follow [the portable evidence contract](PORTABLE_EVIDENCE.md). Include `bundle.json` and exactly its declared evidence files, with matching SHA-256 digests and a cutoff after the observations. Use synthetic data with unfamiliar component names. Change causal structure as well as names. Useful arrangements include a producer upstream of a reporting validator through an intermediate service, a time-expired dependency, and competing failure mechanisms with an independently captured discriminating control.

Record actual and required source facts, their owners, attributes, execution/check bindings and effective times. `applies_to` identifies the validator affected by an upstream fact. The required policy value is observation data that the agent needs. The expected diagnostic answer belongs in a separate evaluator file outside the incident directory.

For a diagnosable case, independently check that the captured mechanism has a compatible successful baseline, affected output, time-valid dependency path, independent unaffected control and a passing rival of a distinct mechanism. Validate operand types and the recorded check predicate semantics. Avoid the earlier developer fixture error of expecting a diagnosis while omitting the distinct-mechanism rival.

For the healthy control, capture complete succeeded executions with positive preserved input/output, passing checks and required/actual comparisons for every check. For insufficient evidence, deliberately omit one essential causal operand or control and document that omission only in the external answer key.

## Freeze and withhold expected answers

Before execution, each author sends only incident files to the other teammate for execution. Keep the expected root producer, reporting component, mechanism, affected components, expected disposition and source rationale in an external answer file. Record the input manifest hash and answer-file hash before starting. The developer and investigation agent receive no answer keys. Upload only files declared in the manifest. Keep answer files outside any runtime bind mount, API payload or repository directory included in a runtime image.

The authors should audit each other's oracle validity from source before dispatch. Preserve any invalid or ambiguous oracle as unscorable, with its original expectation, rather than changing the key after observing the result.

## Execute genuine investigations

Open the [deployed Import Incident page](https://custodian-production-aa92298d.up.railway.app/?view=import). Select **Use Custom Incident Data**. Obtain a dedicated import-only token privately from the owner. This token grants custom import authority. Provider credentials stay on the server. Validate the bundle, then start one investigation. Validation reports zero provider operations. Preserve the browser session for access to results.

If admission is closed or a provider fails, retain the error and stop that attempt. Consult the owner before spending more capacity. Reusing an input after a model result is a retry, which must be counted separately.

An independently enrolled owner may instead use the existing `custodian.qualification` CLI with `--qualification independent` and mount only the incident root read-only. The fourteen-case allowance has three used slots from the earlier developer-run exercise. It grants no provider capacity exemption. The two-teammate run requires current authorized quota and owner coordination.

## Grade and export

Export JSON, readable report and trace while the same session remains active. Record investigation ID, actual provider/model, transitions, terminal status, request/tool counts, tokens, latency and input hashes. The native workflow exports source/evidence integrity and host verification independently. Imported reports expose verified operands, source ownership and causal assessment.

After terminal results, disclose answer keys only to the graders. Score these fields separately.

| Field | Grading rule |
| --- | --- |
| Disposition | Diagnosis, healthy dismissal, insufficient-evidence abstention and provider/runtime failure are separate outcomes. |
| Root component | Match the source producer supported by captured causal facts and dependency paths. Record the reporting validator separately. |
| Mechanism | Match the captured failure mechanism, attribute and valid predicate. A correct component with a wrong mechanism is a mechanism error. |
| Impact | Check the observed affected component and downstream scope against captured dependencies and executions. |
| Controls | Healthy dismissal requires a complete verified passing scope and a null root. Missing causal evidence calls for abstention with explicit gaps. |
| Integrity | Check citations, digests, operand types, population, timing, rival qualification and source provenance. |

Report selected/correct roots, selected/correct mechanisms, diagnosable-case recall, healthy false alarms, correct insufficient-evidence abstentions and provider/runtime failures with exact denominators. Report undefined metrics when a denominator is zero or an oracle is invalid. Count every attempted job and external operation. Separate source-correct diagnoses from uncalibrated host confidence. Preserve failed outputs and each grader's disagreements.

The prior developer-authored exercise is documented separately. These instructions prepare external evaluation. They supply no independently authored answers or completed teammate results.
