# Level 1 evaluation and teammate handover

## Reproduce the public development evaluation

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
