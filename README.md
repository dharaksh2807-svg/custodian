# CUSTODIAN

Evidence-verified, read-only incident intelligence for a live synthetic data platform.

Custodian observes LogiFlow, groups abnormal signals, collects bounded evidence,
requests a provider-backed diagnosis and independently verifies its claims, causal
mechanism and confidence. The enterprise dashboard exposes immutable assessments,
citations, alternatives, uncertainty and measured usage. Human review ends Level 1.

## Qualification status

Retained genuine T01 has a selected 100/100 host assessment from Gemini, with its
original abstention preserved. Retained genuine T02 has a 100/100 host-verified Groq
source-contract diagnosis. Earlier inconclusive attempts remain available in history.
Phase 09 security corrections passed all seven exact-commit CI jobs at
`e30550f3612ee311918024c4b9b51de88b4a405a`.

Phase 09B assessed external AI investigation and recorded a bounded-release NO-GO.
The native AI pipeline requires native typed facts and causal predicates. The portable
workflow supports deterministic snapshot investigation and honest abstention.
Nine inventory labels do not establish broad class accuracy. Independent human/blind
reviews, second-machine installation and organizer confirmations remain open.
Formal acceptance is PARTIAL. [Technical release handover](docs/PHASE_09B_RELEASE_HANDOVER.md)
[Phase 09 corrections](docs/PHASE_09_TARGETED_REMEDIATION.md)

## Start locally

Install Docker with Compose and Python 3. Run from the repository root.

```sh
python3 scripts/setup_local.py
```

Open [the local dashboard](http://127.0.0.1:8000). Fresh setup generates private
mode-0600 credentials and starts PostgreSQL 18, the simulator and the API with compiled
React UI. A repeated startup preserves `.env`, database volumes, credentials and
migration history. Automatic investigations are disabled for this startup. Mock mode
requires no provider key. Observe at least three complete windows before evaluation.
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

This public example is synthetic and uses zero provider requests. Its declared snapshots
are ingested by the local CLI with metadata credentials. Refresh the dashboard
to review the appended snapshot assessment. Its JSON contains the observations,
provenance, claim operands, trace and host confidence. Cloud exports are supplied
telemetry. Direct GCP integration remains unqualified. [Portable format and extension guide](docs/PORTABLE_EVIDENCE.md)

Two additional public examples cover a warehouse quorum precondition and an unfamiliar
cache incident that requires abstention. Their documented format includes original
hashes, typed execution/check bindings and explicit synthetic provenance.

```sh
backend/.venv/bin/python -m custodian.portable \
  --root examples/portable/warehouse-quorum --manifest bundle.json --investigate
backend/.venv/bin/python -m custodian.portable \
  --root examples/portable/unfamiliar-cache --manifest bundle.json --investigate
```

These commands analyze supplied snapshots locally. JSON schemas and exact bounds are
in the format guide. Provider-backed execution of imported bundles remains unqualified. Phase 09C adds
authorized deterministic dashboard upload and paste ingestion.
[Supported portable format](docs/PORTABLE_EVIDENCE.md)

## Development and offline qualification

Use Python 3.12, Node.js 22 and Docker. Dependencies are pinned in the backend and npm
lockfiles. These commands consume zero external provider requests.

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

The source repository is public. Original project source remains under the owner's existing rights. Third-party
components retain their declared licenses. The owner must choose any redistribution
license and confirm organizer compatibility before sharing.

## Import Incident dashboard

The sixth workspace supports deterministic external incident import independently of
external AI integration. Provision its dedicated import capability with
`python3 scripts/authorize_import.py`, recreate the API, and read the private
`.local/import-capability.txt` locally. Enter that import-only value in the dashboard.
Upload/paste a complete import JSON envelope, or select `bundle.json` with its evidence
files. Load sample incident provides a complete working example. Validate & Investigate
uses the existing portable verifier and appends an immutable masked result to history.
[Supported formats, limits and authorization](docs/PORTABLE_EVIDENCE.md)
