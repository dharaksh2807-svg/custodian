# Offline Phase 05 confidence policy

This directory contains the independently testable numerical component of Blueprint H2. G04 remains PARTIAL. Runtime evidence verification, causal qualification, persistence and API integration are scheduled in the [implementation plan](../../docs/superpowers/plans/2026-12-20-phase05-evidence-verification.md).

## Execution and isolation

Run from the repository root with the existing Python 3.12 environment.

```sh
backend/.venv/bin/python -m unittest discover -s offline/phase05 -v
backend/.venv/bin/ruff check --config backend/pyproject.toml offline/phase05
backend/.venv/bin/ruff format --check --config backend/pyproject.toml offline/phase05
backend/.venv/bin/mypy --strict --python-version 3.12 offline/phase05
```

The component imports standard-library modules only. It receives immutable host assessments and returns immutable scoring decisions. Docker's runtime COPY paths, backend package discovery, existing test discovery and runtime imports exclude this directory. Public deterministic fixtures stay alongside the offline code. The deployed agent has no path to these fixtures.

`Assessment` is a trusted host interface. An evidence-verification layer must establish each indicator, canonical contradiction identity, source-group independence and missing category before constructing it. Directly translating model flags, citation counts or narrative certainty into this interface would bypass the intended trust boundary. A selected candidate here is a numerical policy decision. Final verification authority belongs to the future canonical-evidence verifier and lifecycle transaction.

## Default policy

The policy version is `confidence-h2-v1`. Every scoring result includes this version and the SHA-256 digest of the complete sorted-JSON policy configuration. This digest identifies the configuration for reproducibility. Reviewed configuration changes require a new version. Mandatory caps, penalties and acceptance floors enforce at least the blueprint's conservative bounds.

| Term | Values | Contribution | Rationale from Blueprint H2 |
|---|---|---|---|
| M | 0 or 1 | 30M | A specific independently supported mechanism carries the greatest weight |
| T | 0 or 1 | 20T | The cause must precede the effect in the relevant scope |
| D | 0 or 1 | 15D | The affected component must lie on the valid directed dependency path |
| S | 0, 0.5 or 1 | 20S | Corroboration from additional independent observation families reduces reliance on one captured source |
| A | 0 or 1 | 15A | A discriminating observation must meaningfully evaluate an alternative |
| C | 0, 1 or 2 | −25C | Material contradictory predicates outweigh extra corroboration |
| U | 0, 1 or 2 | −15U | Missing required categories reduce evidentiary strength |

`raw = 30M + 20T + 15D + 20S + 15A - 25C - 15U`

Clamp to the integer range 0–100, then apply every applicable cap. For a customized odd corroboration weight, round its half-contribution down before summing. Default weights produce integer contributions exactly.

The source families are upstream counts/requests, run/quality state, changes/artifacts, downstream metrics/stats and dependency graph. One family yields S=0, two yield S=0.5 and three or more yield S=1. The host must deduplicate shared underlying records before assigning these families. Several queries over the same pipeline run cannot manufacture independence. A fresh evidence UUID carries no scoring weight.

C uses unique canonical contradicted-predicate keys, capped at two penalties. The host constructs keys from observation identity and predicate, independently of model claim IDs. U is the union of missing mechanism, time, dependency and affected-output categories, including incomplete coverage. U penalties saturate at two while every missing category remains visible.

## Caps and gates

| Condition | Maximum score | Acceptance effect |
|---|---|---|
| Missing mechanism, invalid necessary edge or fewer than two independent source groups | 49 | Blocks candidate eligibility |
| Missing required category, unchecked alternative or unresolved material contradiction | 69 | Blocks candidate eligibility |
| Unverified essential claim or unestablished symptom | 49 | Blocks candidate eligibility |
| Missing relevant negative-control assessment | 69 | Blocks candidate eligibility |
| Critical integrity failure or decisive contradiction | 0 | Disqualifies the candidate regardless of raw arithmetic |

The last three rows make the owner's explicit integrity, essential-claim and negative-control requirements visible in the numerical interface. Applying zero after disqualification preserves the raw breakdown for auditing and gives the final score a low band. A host can mark a negative-control assessment complete only after evaluating the relevant control or recording an evidence-based explanation that the particular control does not apply.

Eligibility additionally requires a score of at least 70 and every required observation, verified essential claim, checked alternative and relevant negative-control assessment. Selection requires a margin of at least 15 over every plausible rival. A rival with incomplete evidence still participates in the margin. A host-established decisive contradiction disqualifies it from competition. A critical integrity failure in any assessment vetoes the entire selection, including a failure affecting an alternative. Canonical integrity failures must also veto the affected investigation at integration time.

Bands are low below 60, medium from 60 through 79 and high from 80. These values describe an uncalibrated evidence-strength heuristic. Statistical calibration requires representative validation data and remains unestablished. The score carries no probability interpretation. Increasing citation count or repeating observations has no input into the formula.

## Remaining verification boundary

The generic tests construct host assessments explicitly. Their expected values verify arithmetic, gates and ranking. Correctness of those host assessments requires canonical-evidence integrity checks, typed semantic predicates and independent causal assessment under Tasks 2–3. False alarms need a separate measured-health justification. Provider failures, incomplete evidence and multiple plausible explanations require explicit abstention through the later result/lifecycle layer.

See the [Phase 05 acceptance report](../../docs/PHASE_05_ACCEPTANCE_REPORT.md) for actual test results, measurements and the remaining G05 gates.
