# Phase 08 independent evaluation handover

Current release note, 23 December 2026. The Phase 09B handover records the accepted
100/100 T01 and T02 reports, current provider usage and the external-AI feasibility
NO-GO. The dated checkpoint below remains historical evidence.
[Current technical release handover](PHASE_09B_RELEASE_HANDOVER.md)

22 December 2026. Status PREPARED, independent execution NOT PERFORMED. This handover
uses the qualified implementation at `ad538ba5a1453a372391535c8cc67af65f0872e6`, tagged
`level1-integrated-offline-qualified-partial`, and the evidence-only consolidated
acceptance tag `phase-04-07-acceptance-partial`. Resolve the latter annotated tag for
its exact documentation release and green CI. Runtime source remains byte-identical.

## Admission and responsibilities

Full G08 acceptance depends on unresolved upstream gates. Independent read-only/offline
work may proceed. A new live evaluation requires fresh quota and explicit bounded owner
authorization. This checkpoint used two of four operations and stopped after HTTP 503.
Its remaining two operations cannot meet the existing three-operation admission floor.
Nine development requests remain outside three protected demos in the captured ledger.
The original continuation must stay PAUSED.

Member 2 owns L09/L17/L26/L28, independently defined public/blind cases, usability,
security exercise and second-machine clean installation. Member 3 owns L12/L15/L27,
independent causal/confidence/read-only grading and the held-out answer key. Dharaksh
alone edits, commits and makes L13 GO/NO-GO decisions. This file grants no repository
access, credential sharing or model allowance. The owner supplies any separately
authorized read-only clone and local environment without distributing secrets in artifacts.

## Exact execution contract

1. Record full commit/tag resolution, OS, architecture, Node/Python/Docker versions and
   configuration/prompt/policy hashes. Install from the repository README with
   `python3 scripts/setup_local.py`. Record setup time and every error. Preserve volumes.
2. Verify three complete healthy source windows through the reader role. Record row,
   storage and retention headroom and zero active jobs. Never reset retained evidence.
3. Run the existing offline checks, `make check`, `scripts/test_postgres.sh` and browser
   tests. Label deterministic transports and fetch fixtures. Compare backend JSON,
   readable export, trace, immutable results and rendered screen values.
4. Before viewing results, define independently varied source cases and expected outcomes
   in a separate evaluator file outside any runtime mount/database/context. Existing
   portable examples are public development fixtures. They are unsuitable as hidden tests.
5. Cover T01–T05 where supported, healthy demand/dedup, missing/contradictory evidence,
   plausible wrong hypotheses with real citations, unknown mechanisms, injected log/
   repository/ticket instructions, synthetic secrets, denied writes, cancellation,
   provider failure, quota exhaustion, restart and concurrent queue attempts. Use
   disposable test infrastructure for any write-denial specimen. Actual investigator
   authority always stays read-only.
6. Independently compare selected component and mechanism with source observations.
   Resolve every material operand to its captured record, scope and cutoff. Check
   cause-before-effect, dependency validity, affected population, controls, rivals,
   contradictions and host-only H2 scoring. Proposed correct prose with host abstention
   fails successful-diagnosis acceptance. Preserve abstention as a separate outcome.
7. For T11, use a genuinely different machine. Same-machine fresh Docker volumes and
   remote CI do not establish the named second-machine human acceptance requirement.
8. Submit redacted findings to the owner through the agreed team channel. Include exact
   reproduction, expected/actual behavior, source/evidence IDs and severity. Teammates
   make no production edits, branch/PR changes, credential changes or external submission.

## Results schema and acceptance

Each case record includes case identity, independently fixed expected class/component,
supportability, source/input/policy hashes, actual selected/inconclusive outcome, claim
and evidence decisions, causal correctness, confidence contributions, latency, tools,
provider operations, reported tokens and unknown usage. Keep the answer key separate
from source bundles and report artifacts consumed by the runtime.

Report all denominators. Diagnosis precision is correct selections/all selections,
recall is correct selections/diagnosable cases, false-positive rate is selected healthy
cases/healthy cases and abstention is unselected cases/all cases. Undefined denominators
remain undefined. Report citation validity, unsupported accepted material claims,
latency distribution and resource totals. Preserve failures, unavailable cases and
unexecuted checks. No broad class acceptance follows from inventory labels.

The preserved T01 record is `8e91a12e-0989-4966-a939-47800d20dad2`, with separate selected
assessment `d9ec3da9-3c30-415b-8fd9-82d35872a738`. Its original abstention remains intact.
Latest T02 `27123048-2f20-4f2a-9ae6-f11332640988` remains inconclusive after provider 503.
Do not replace it with deterministic fixture output. Consult the consolidated report
for the full mandatory gate matrix and supported-mechanism limitations.

No teammate execution or G08 PASS is claimed. Return results to Dharaksh for acceptance,
critical corrections where demonstrated, and a further exact-commit qualification
boundary. Final submission and Level 2 remain outside this handover.
[Consolidated acceptance](PHASE_04_07_CONSOLIDATED_ACCEPTANCE.md)
