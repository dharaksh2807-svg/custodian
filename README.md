# CUSTODIAN

Evidence-verified, read-only incident intelligence for a live synthetic data platform.

Custodian observes LogiFlow, groups abnormal signals, collects bounded evidence,
requests an autonomous Gemini diagnosis, and independently verifies its claims,
causal mechanism and confidence. The dashboard exposes the immutable assessment,
citations, alternatives, uncertainty and actual execution usage. Human review ends
this Level 1 workflow.

## Qualification status

G04 and G05 are released. Retained genuine T01 has a separate selected host assessment
at 100/100, with its original abstention preserved. Genuine T02 attempts collected
typed contract evidence but synthesis returned HTTP 503. The latest checkpoint used
one count and one generation, then stopped without an availability retry. It remains inconclusive. Current hybrid-v4 retry-count reuse has offline qualification.
Nine broad failure classes have playbooks and portable evidence inventories. Class-wide
Gemini qualification remains incomplete. See the consolidated report for actual scope,
measurements and release identity. [Completion report](docs/LEVEL1_COMPLETION_REPORT.md)

Current formal Phases 00–07 acceptance remains PARTIAL, with genuine T02, named
independent reviews and second-machine testing outstanding. The main project is
not declared complete. [Acceptance matrix](docs/PHASE_04_07_CONSOLIDATED_ACCEPTANCE.md),
[Phase 08 handover](docs/PHASE_08_INDEPENDENT_EVALUATION_HANDOVER.md)

## Start locally

Install Docker with Compose and Python 3. Run from the repository root.

```sh
python3 scripts/setup_local.py
```

Open [the local dashboard](http://127.0.0.1:8000). Fresh setup generates private
mode-0600 credentials and starts PostgreSQL 18, the simulator and the API with compiled
React UI. A repeated startup preserves `.env`, database volumes, credentials and
migration history. Automatic investigations are disabled for this startup. Mock mode
requires no Gemini key. Observe at least three complete windows before evaluation.
Existing installations keep their configured port and provider mode.

Docker data remains local. Stop containers with `docker compose stop`. Setup never
removes volumes or evidence. Additive existing-installation upgrades use
`python -m logiflow.migrate --preserve-credentials` through the offline migration
service. [Environment and roles](docs/ENVIRONMENT_SETUP.md)

## Portable evidence and a zero-provider demonstration

The owner-defined bundle schema supports bounded repository/configuration snapshots,
logs, history and structured telemetry. Its local adapter can verify an instrumented
precondition failure with a compatible baseline, bound downstream failure, controls
and independent rival checks. Unsupported or ambiguous mechanisms abstain.

```sh
docker compose run --rm --no-deps \
  -v "$PWD/examples/portable/precondition:/snapshot:ro" \
  --entrypoint python api -m custodian.portable \
  --root /snapshot --manifest bundle.json --investigate --persist
```

This public example is synthetic and uses zero provider requests. Refresh the dashboard
to review the appended snapshot assessment. Its JSON contains the observations,
provenance, claim operands, trace and host confidence. Cloud exports are supplied
telemetry. Direct GCP integration remains unqualified. [Portable format and extension guide](docs/PORTABLE_EVIDENCE.md)

## Development and offline qualification

Use Python 3.12, Node.js 22 and Docker. Dependencies are pinned in the backend and npm
lockfiles. These commands consume zero Gemini requests.

```sh
uv venv --python python3.12 backend/.venv
uv pip install --python backend/.venv/bin/python -r backend/requirements.lock
uv pip install --python backend/.venv/bin/python --no-deps -e backend
npm --prefix frontend ci --no-audit --no-fund
make check
scripts/test_postgres.sh
npm --prefix e2e ci --no-audit --no-fund
npx --prefix e2e playwright install chromium
make test-e2e
backend/.venv/bin/python scripts/evaluate_level1.py --output .local/evaluation.json
```

The PostgreSQL suite uses its fixed disposable tmpfs project. Its reset fixtures remain
outside the deployed image. Browser checks support `E2E_BASE_URL`, `E2E_JOB_ID` and
`E2E_PORTABLE_CASE_ID` for actual retained data. Data-dependent browser cases explicitly
skip when those records are absent. [Independent evaluation guide](docs/LEVEL1_EVALUATION.md)

## Runtime boundaries

- Source access uses fixed parameterized SELECT queries on curated views. Simulator,
  reader, metadata and offline bootstrap credentials remain separated.
- Investigations retain 300-second deadlines, 60-second clipped provider timeouts,
  eight external operations, twelve tools, 24,000 input tokens, existing gathering
  output and 4,096 synthesis/thinking limits. Quota, cancellation, queue and three-demo
  protections remain enforced.
- Canonical hashes bind sanitized observations. Every selected material claim requires
  typed operands and causal qualification. Confidence is a host-calculated heuristic.
- Snapshot paths refuse traversal, symlinks, hardlinks, special files and outbound URLs.
  Imported snapshots have no provider-dispatch adapter. Recognizable secrets and
  structured sensitive fields are masked. Injection flags remain heuristic.
- The original continuation remains paused. New live requests require safe admission,
  current authorized quota and sufficient remaining checkpoint allowance.

## Submission materials

Use the four-page design, demonstration sequence, usage declaration, coverage matrix
and owner checklist. Private JSON/text reports and traces are prepared separately
under ignored local submission output. External submission, repository visibility and
access remain owner actions. [Submission guide](docs/LEVEL1_SUBMISSION.md),
[design source](docs/LEVEL1_DESIGN.md), [third-party notices](docs/THIRD_PARTY_NOTICES.md)

Original project source remains private under the owner's existing rights. Third-party
components retain their declared licenses. The owner must choose any redistribution
license and confirm organizer compatibility before sharing.
