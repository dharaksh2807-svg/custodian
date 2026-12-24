# Level 1 evaluation and teammate handover

[Immediate two-teammate handover](INDEPENDENT_TEAMMATE_EVALUATION.md) covers clean installation, independent case authoring, withheld answer keys and separate root/mechanism grading.

## Targeted agent-blinded checkpoint, 24 December 2026

Three of the fourteen prepared slots have now been executed under the final targeted owner authorization. Inputs and a separate answer-key digest were frozen before runtime. Frozen-key agreement was 2/3. A post-run source audit found one invalid expected-diagnosable key because it omitted a distinct-mechanism rival. The two scorable cases passed, comprising one diagnosis and one insufficient-evidence abstention. The generator defect and original results remain published. This developer-run exercise establishes a very small agent-blinded result. External evaluator independence and a reliable diagnostic-accuracy estimate remain pending. Eleven prepared slots remain unused. This checkpoint supersedes earlier unexecuted-slot statements below.

[Protocol, actual results, oracle audit and traces](../submission/evidence/targeted-final/README.md)

## Historical development evaluation

Install the locked backend development environment, then run from the root.

```sh
backend/.venv/bin/python scripts/evaluate_level1.py --output .local/evaluation.json
make check
scripts/test_postgres.sh
```

This executes zero provider requests. Fixture construction and expected answers stay
in tests/evaluator code outside runtime images. It measures one narrow bound-precondition
mechanism with two different component/population structures across nine inventory
labels. The report preserves every positive result, six missing/healthy/unknown cases,
individual fault observations, latency, tools and exact denominators. It cannot establish
broad class acceptance or hidden-case performance.

Measured on 22 December, 18/18 diagnosable synthetic cases selected the correct bound
component, 6/6 required abstentions abstained, 5/5 damaging synthetic fault scenarios
were detected and 0/80 healthy or benign-control windows emitted real incidents. Benign
controls include demand surges and duplicates with preserved output. These are
single-developer deterministic measurements. Genuine diagnosis coverage is reported
separately in the completion report.

## Independent teammate exercise

Independent teammate and second-machine evaluation have not occurred. Use a fresh
read-only clone and `python3 scripts/setup_local.py`. Record commit, OS/architecture,
Docker/Node/Python versions, setup time, health, three complete windows and failures.
Preserve the volume. Run the public portable example and read JSON/text exports.
Confirm its synthetic provenance, two tool operations and zero provider requests.

Prepare a bounded owner-approved bundle using independently chosen component names,
counts and telemetry. Keep the expected answer and fault label in a separate evaluator
file outside the snapshot root. Exercise a supported condition, healthy control,
missing control, reversed cause/effect, contradictory failed check, wrong hypothesis,
unknown mechanism, injection text and sensitive-data specimen. Use only synthetic
secrets. Compare source bytes before and after every run. A selected wrong component
is an error. An honest abstention remains a separate result.

Record case count, diagnosable/healthy/ambiguous counts, selected/correct diagnoses,
false positives, abstentions, verified/invalid citations, latency, tools, tokens and
provider requests. Compute precision as correct selections divided by all selections,
recall as correct selections divided by diagnosable cases, and false positives as
selected healthy cases divided by healthy cases. Report undefined metrics where the
denominator is zero. Independently check all material operands, scope, mechanism,
time, dependencies, controls and rivals against source observations.

No new live run is safely admitted under the current checkpoint remainder. The owner
must resolve request attribution or provide a new bounded decision, verify provider
quota and preserve three demos before any future live test. A fresh teammate test
must never use the retained expected cause as model context. No held-out evaluation
manifest may be mounted into a runtime container.

## Security and failure qualification

The mandatory regression suite includes source role denial, unknown-tool auditing,
canonical tampering, wrong claims with real citations, contradictory and missing
operands, cancellation in every provider stage, timeout clipping, quota waits, provider
failures, restart, concurrent queues and terminal persistence. New portable tests add
traversal, URLs, symlinks, digest mismatch, future data, operand binding and immutable
metadata/API export. Browser tests use actual backend data and explicitly skip absent
retained-record fixtures. Audit results and exact counts are in the completion report.

## Final independent allowance and genuine execution interface

24 December 2026 IST. This section supersedes earlier checkpoint admission statements.
The enrolled local owner has a separate fourteen-investigation allowance identified by
`level1-independent-evaluation-1`. Failed jobs count and idempotent repeats do not allocate
a second job. It grants no public admission, credentials, quota increase or demo access.
No independent case, hidden answer key or blind investigation has been generated or run.

Independent evaluators prepare nine official-class diagnosable cases, one unfamiliar
class, two insufficient-evidence controls and two healthy controls. Only incident inputs
enter the mounted snapshot directory. Expected components, mechanisms and grading remain
on the evaluator's separate machine. The developer must not inspect those answers.
Use supported typed evidence, preserve competing hypotheses and vary names and dependencies.
A preferred 26-case evaluation needs a further explicit allowance beyond these fourteen.

```sh
docker compose --profile owner run --rm --no-deps \
  -v "$PWD/.local/evaluator-input:/app/input:ro" \
  -v "$PWD/.local/evaluator-exports:/app/results" \
  --entrypoint python owner-cli -m custodian.qualification \
  --root /app/input --output /app/results/case-01 --provider groq \
  --qualification independent --live
```

The command requires the enrolled OS owner and current actual authorized quota. It uses
the ordinary worker, tools, model, host verifier and accounting. Public API payloads cannot
select this allowance. Store output in a new directory for every job. `report.json`,
`report.txt`, `trace.json`, `provenance.json`, `usage.json` and `manifest.json` preserve
immutable identities and checked digests. Exports use private file permissions. Retain
stdout's job identity if an external process interruption occurs. Never restart a case
without checking its original job and accounting first.

Use `docs/schemas/independent-evaluation-1.schema.json` for independent grading. Record
source/input/candidate hashes, provider/model, actual quota, all failed calls and unknown
usage. Confirm mechanism, producer versus validator, affected output, timeline, scope,
negative controls, plausible rivals and every material citation. Report native and
imported provenance separately. Measure precision, recall, abstention and false alarms
with exact denominators. A 100/100 host score is evidence strength under its policy.
Independent accuracy remains unmeasured until this subsequent evaluation completes.
