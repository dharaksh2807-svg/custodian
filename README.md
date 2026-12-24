# CUSTODIAN

Evidence-verified, read-only incident intelligence for a live synthetic data platform.

Custodian observes LogiFlow, groups abnormal signals, collects bounded evidence,
requests a provider-backed diagnosis and independently verifies its claims, causal
mechanism and confidence. The enterprise dashboard exposes immutable assessments,
citations, alternatives, uncertainty and measured usage. Human review ends Level 1.

## Hackathon Submission

## Latest deadline-bound disposition, 24 December 2026

**PARTIAL.** Native interface correction `b5ece2c` passed all seven CI jobs but remains genuinely unvalidated after a fresh Gemini HTTP 503. Its promotion gate retained the prior `e20ee4f` application. Gemini's application cap is corrected to its registered provider limit of 20 under standing authorization, with all three demo reserves retained. A fresh local API/dependency case used two Groq generations and 6,171 measured tokens but remained inconclusive after an incompatible predicate and a quota-blocked repair. One additional Gemini operation has unknown token usage. Public imported admission is at 6/6. No external teammate bundle was available. Quality, healthy, unfamiliar and independent qualification remain open.

[Actual results, expected-versus-actual table, sanitized genuine traces and usage](submission/evidence/deadline-final/README.md). Historical results below retain their original scope.



| Required deliverable | Judge-accessible artifact |
| --- | --- |
| Code | [Source repository](https://github.com/dharaksh2807-svg/custodian) |
| README | [This README](README.md) |
| Design document | [Four-page design PDF](output/pdf/LEVEL1_DESIGN.pdf) · [source](docs/LEVEL1_DESIGN.md) |
| Approval packages | [Level 1 diagnostic packages](submission/evidence/README.md) |
| Reasoning traces | [Reasoning and tool-trace index](submission/evidence/README.md#case-index) |
| Usage declaration | [Measured usage](docs/LEVEL1_USAGE.md) |

[Live dashboard](https://custodian-production-aa92298d.up.railway.app) · [Submission guide](docs/LEVEL1_SUBMISSION.md) · [Third-party notices](docs/THIRD_PARTY_NOTICES.md)

The packages support human review of read-only Level 1 diagnoses. Level 2 remediation
approval functionality and execution are not implemented in this release. The portal's
use of “approval packages” should be confirmed against that distinction.

| Evidence | Factual result and scope |
| --- | --- |
| Genuine investigations | Retained T01/T02 and hosted sample/custom have selected host diagnoses; a local native run diagnosed filtering at 100/100 heuristic confidence. The latest genuine hosted native result remains inconclusive at 49/100 after all six captures passed integrity checks. [Case reports](submission/evidence/README.md#case-index) retain failures and uncertainty. |
| Deterministic qualification | 18/18 synthetic diagnosable cases in a narrow bound-precondition evaluation; this is not broad class acceptance. [Evaluation](docs/LEVEL1_EVALUATION.md) |
| Heuristic confidence | Some selected diagnoses scored 100/100 on an uncalibrated host evidence-strength heuristic; this is not diagnostic accuracy. |
| Independent evaluation | Three developer-run agent-blinded holdouts yielded 2/3 frozen-key agreement. One diagnosis expectation proved invalid on source audit. The two audited valid cases passed, including the insufficient-evidence control. External independent testing, broader acceptance and dependable public-provider availability remain open. [Current qualification](docs/PHASE_09D_ACCEPTANCE_REPORT.md) |

## Qualification status

Native LogiFlow incidents and imported snapshot incidents share bounded provider-backed
investigation, evidence integrity, independent host verification and immutable reporting.
Retained genuine T01 and T02 have selected 100/100 host assessments. Their original
records and earlier abstentions remain preserved. Phase 09D also has genuine verified
local imported, hosted default-sample and authorized hosted-custom diagnoses. A fresh local native investigation now has an evidence-verified diagnosis. The latest hosted native
production result remains inconclusive at 49/100. Its model proposal omitted required metric operands and used a count predicate on a text status. Earlier 0/100 and interrupted records remain preserved. Several class/control gates and
judge-facing provider availability remain open. The current acceptance report lists
actual case IDs, models, failures, coverage, usage and every remaining gate.

Confidence is an uncalibrated host heuristic. Development examples and deterministic
replays establish their measured scope. Three agent-blinded synthetic holdouts are measured in the submission package. External independent diagnostic accuracy remains
unevaluated. Level 1 ends with evidence-grounded diagnosis and human review.
[Current qualification](docs/PHASE_09D_ACCEPTANCE_REPORT.md)

```mermaid
flowchart LR
  A[Abnormal signal] --> B[Admission and one bounded worker]
  B --> C[Playbooks and model-selected read-only tools]
  C --> D[Masked evidence and immutable provenance]
  D --> E[Provider hypotheses and diagnosis]
  E --> F[Independent causal verifier and confidence]
  F --> G[JSON, readable report, trace and human review]
  F -->|missing evidence| C
```

## Judge workspace

Open the deployed dashboard and select **Import Incident**. **Try Sample Incident** is selected by default. The server supplies the incident evidence
and its authorized provider. Judges need no upload, import token or provider credentials.
A successful start creates a new investigation with visible progress, tool calls,
source citations, alternatives, host confidence and JSON/text/trace downloads.
[Production dashboard](https://custodian-production-aa92298d.up.railway.app)

Select **Use Custom Incident Data** to expose file upload, JSON paste and the dedicated
import-token field. Supply `bundle.json` with its declared evidence files, or a complete
`custodian-import-1` envelope. The server checks authorization, source hashes and bounds.
Keep provider credentials on the server. An operator can provision local import-only
authority with `python3 scripts/authorize_import.py`. This capability grants no owner
or provider-profile authority. [Incident format](docs/PORTABLE_EVIDENCE.md)

Session cookies protect imported history for 24 hours. Export results while that session
remains available. New execution, retained history, deterministic snapshots, inconclusive
results and provider failures have distinct states. Current public admission is bounded
to six imports per rolling 24 hours, two jobs/session and four sessions/client. Provider
availability, actual quotas, protected reserves and storage can close admission earlier.
The application reports that closure explicitly. [Demo and fallback](docs/LEVEL1_SUBMISSION.md)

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
in the format guide. The judge workspace provides genuine provider-backed investigation of imported bundles.
The separate portable CLI above remains a zero-provider deterministic workflow.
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
  Imported provider dispatch uses masked, bounded snapshots. Recognizable secrets and
  structured sensitive fields are masked. Injection flags remain heuristic.
- The original continuation remains paused. New live requests require safe admission,
  current authorized quota and sufficient remaining checkpoint allowance.

## Submission materials

Use the four-page design, demonstration sequence, usage declaration, coverage matrix
and owner checklist. Sanitized genuine report and trace projections are available in the public evidence index.
Original private evidence remains unchanged. External submission remains an owner action. [Submission guide](docs/LEVEL1_SUBMISSION.md),
[design source](docs/LEVEL1_DESIGN.md), [third-party notices](docs/THIRD_PARTY_NOTICES.md)

The source repository is public. Original project source remains under the owner's existing rights. Third-party
components retain their declared licenses. The owner must choose any redistribution
license and confirm organizer compatibility before sharing.

## Owner qualification and independent evaluation preparation

The enrolled local OS owner can run bounded development inputs and export complete
private result packages. Use an incident root containing only the supported input and
its declared evidence. Keep expected answers outside that root.

```sh
docker compose --profile owner run --rm --no-deps \
  -v "$PWD/.local/development-input:/app/input:ro" \
  -v "$PWD/.local/qualification-results:/app/results" \
  --entrypoint python owner-cli -m custodian.qualification \
  --root /app/input --output /app/results/case-01 --provider groq \
  --qualification development --max-requests 4 --live
```

The final development checkpoint allows twenty additional jobs. A separate fourteen-case
independent allowance is prepared for the subsequent authorized evaluation stage.
Neither exemption is selectable through public API payloads. Global provider quotas,
source integrity, storage, deadlines, request limits and three demos continue to apply.
Three prepared evaluation slots have now been used for developer-run agent-blinded holdouts. [Independent handover](docs/LEVEL1_EVALUATION.md)
