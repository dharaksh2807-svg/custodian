# CUSTODIAN

Custodian turns a reported pipeline symptom into an evidence-grounded diagnosis. It observes the synthetic LogiFlow platform or a supplied incident snapshot, gathers bounded read-only evidence, asks an AI provider to assess causes, and independently verifies the result before selecting a root component.

## Judge quick start

1. **[Open the retained genuine investigation reading room](submission/evidence/judge-gallery/README.md).** No credentials, uploads or provider requests are needed. Each case includes its actual evidence, causal assessment, hypotheses, complete sanitized trace and usage. This path remains available during provider outages and exhausted live-import quotas.
2. **[Open the live dashboard](https://custodian-production-aa92298d.up.railway.app).** Inspect the running synthetic platform and preserved native incident history. Fresh execution has separate admission and availability limits.
3. **[Reproduce locally](#reproduce-locally)** with the pinned repository setup and explicitly labeled zero-provider examples.

### Three strongest retained genuine results

These are completed historical executions against synthetic evidence. Opening a report performs no rerun.

| Genuine result | Environment | Verified finding | Historical operations / tokens |
| --- | --- | --- | --- |
| [Native filtering](submission/evidence/judge-gallery/native/README.md) | Local native LogiFlow | `normalize_transform` / filtering, 90 eligible events to 60 outputs | 1 Groq generation / 4,853 |
| [Hosted sample quorum](submission/evidence/judge-gallery/hosted-sample/README.md) | Railway, supplied snapshot | `warehouse/loader` / required quorum 3, actual 1 | 2 Gemini generations / 6,348 |
| [Hosted custom access denial](submission/evidence/judge-gallery/hosted-custom/README.md) | Railway, supplied snapshot | `collector/node-b` / required read access true, actual false | 2 Groq generations / 5,517 |

Each selected host assessment scored **100/100 on an uncalibrated evidence-strength heuristic**. Diagnostic accuracy and statistical calibration require independent evaluation. These selected successes establish their recorded case scope. [All historical results and failures](submission/evidence/README.md) remain available.

**Overall qualification remains PARTIAL.** Hosted native structured generation remains unqualified after a genuine Gemini 503. The fresh API/dependency case remained inconclusive after an incompatible predicate and a quota-blocked repair. Genuine quality, healthy-dismissal, unfamiliar-mechanism and external independent evaluation gates remain open. [Current acceptance and actual failed results](submission/evidence/deadline-final/README.md)

## Principal differentiators

- **Independent host verification.** Typed source operands, matched populations, chronology, dependency paths, a compatible baseline, unaffected controls and rival checks qualify a selected diagnosis. Missing support retains abstention.
- **Source attribution.** The evidence contract separates the reporting component, selected source producer, failure mechanism and observed downstream effect.
- **Inspectable provenance.** Recorded tools, observations, public model hypotheses, translations, verification, alternatives and usage remain linked through immutable records and hashes.
- **Read-only boundaries.** Fixed SELECT tools, separate source and metadata roles, bounded requests, authorization and protected reserves constrain execution. Level 1 ends at human review.

## Hackathon submission

| Required deliverable | Judge-accessible artifact |
| --- | --- |
| Code | [Public repository](https://github.com/dharaksh2807-svg/custodian) |
| README | [This README](README.md) |
| Design document | [Four-page design PDF](output/pdf/LEVEL1_DESIGN.pdf) · [design source](docs/LEVEL1_DESIGN.md) |
| Approval packages | [Level 1 diagnostic reading room](submission/evidence/judge-gallery/README.md) · [complete evidence archive](submission/evidence/README.md) |
| Reasoning traces | [Three genuine case traces](submission/evidence/judge-gallery/README.md#what-to-inspect) · [historical trace index](submission/evidence/README.md#case-index) |
| Usage declaration | [Measured usage and unknown-token disclosures](docs/LEVEL1_USAGE.md) |

These packages support read-only Level 1 diagnosis and human review. Level 2 remediation approval and execution are outside this release. [Submission guide](docs/LEVEL1_SUBMISSION.md) · [Third-party notices](docs/THIRD_PARTY_NOTICES.md)

## Repository, deployment and CI

| Item | Version and verification |
| --- | --- |
| Repository HEAD | [Current `main` commit](https://github.com/dharaksh2807-svg/custodian/commits/main). It includes native reference-contract candidate `b5ece2c` and later documentation/evidence changes. |
| Healthy production application | [`e20ee4f0b6d0fbe7058e7bc1f8616b19ab700214`](https://github.com/dharaksh2807-svg/custodian/tree/e20ee4f0b6d0fbe7058e7bc1f8616b19ab700214). [Live revision](https://custodian-production-aa92298d.up.railway.app/api/v1/health) · [readiness](https://custodian-production-aa92298d.up.railway.app/api/v1/ready) |
| Last verified submission baseline | [`5824214`](https://github.com/dharaksh2807-svg/custodian/commit/582421480a1be89f4c2d04473fdbe817ecace615), [all seven mandatory CI jobs passed](https://github.com/dharaksh2807-svg/custodian/actions/runs/51602716896) |
| Current branch CI | [Latest `main` CI runs](https://github.com/dharaksh2807-svg/custodian/actions/workflows/ci.yml?query=branch%3Amain) |

The native candidate passed offline CI but its genuine hosted attempt received a provider 503, so its promotion gate retained the prior application. The reading room labels the original environment and execution time of every retained case. Repository HEAD and production are separate versions.

The verified baseline passes 522 backend/security tests, 261 PostgreSQL tests, 19 frontend tests and two browser checks. Two data-dependent browser checks explicitly skip without retained records. Eight accepted imported-result replays preserve identical translated drafts, roots and scores. [Acceptance details and history](docs/PHASE_09D_ACCEPTANCE_REPORT.md) · [Judge-access verification](docs/JUDGE_READINESS_VERIFICATION.md)

## Reproduce locally

Install Docker with Compose and Python 3, clone this repository, then run from its root.

```sh
python3 scripts/setup_local.py
```

Open [the local dashboard](http://127.0.0.1:8000). Fresh setup generates private mode-0600 credentials and starts PostgreSQL 18, the simulator and FastAPI with the compiled React UI. The initial mock mode needs no provider key. Existing installations retain their configuration and data. Observe at least three complete source windows before evaluation. [Setup and role details](docs/ENVIRONMENT_SETUP.md)

### Explicitly deterministic, zero-provider example

```sh
docker compose run --rm --no-deps \
  -v "$PWD/examples/portable/precondition:/snapshot:ro" \
  --entrypoint python api -m custodian.portable \
  --root /snapshot --manifest bundle.json --investigate
```

This command verifies the supplied synthetic snapshot deterministically. The retained reading-room cases above contain actual provider-backed executions. New model runs can vary. [Portable evidence contract and extension guide](docs/PORTABLE_EVIDENCE.md)

### Development checks

Development uses Python 3.12, Node.js 22, uv and Docker. Install the locked dependencies, then run the existing checks. The earlier setup command supplies the local API used by browser tests.

```sh
uv venv --python python3.12 backend/.venv
uv pip install --python backend/.venv/bin/python -r backend/requirements.lock
uv pip install --python backend/.venv/bin/python --no-deps -e backend
npm --prefix frontend ci --no-audit --no-fund
npm --prefix e2e ci --no-audit --no-fund
npx --prefix e2e playwright install chromium
make check
scripts/test_postgres.sh
make test-e2e
```

The PostgreSQL tests use a disposable isolated project. Source evidence, database roles and application volumes remain separate. [Independent teammate instructions](docs/INDEPENDENT_TEAMMATE_EVALUATION.md) · [Evaluation scope and limitations](docs/LEVEL1_EVALUATION.md)

## Fresh investigations and access boundaries

In the live dashboard, **Import Incident → Try Sample Incident** uses server-held provider credentials and needs no upload or access token. Fresh starts are subject to actual provider capacity, the three-operation admission floor and six imported jobs per rolling 24 hours. The last measured public import balance was 6/6. [Timestamped provider readiness and reset policies](docs/JUDGE_PROVIDER_READINESS.md)

**Use Custom Incident Data** retains upload, JSON paste, validation and the dedicated import-only authorization token. A custom-import token grants no provider-profile or owner authority. Live imported history is session-scoped for 24 hours. Public reading-room copies are separately sanitized and grant no session access.

Retained genuine executions, fresh executions, mock investigations, deterministic demonstrations, provider failures and diagnostic abstentions have distinct meanings. The reading room remains the credential-free evaluation path when fresh admission is closed.

## Technical scope and detailed records

The investigator uses bounded read-only tools against curated source views. Separate roles own source simulation, source reads, metadata and offline migrations. Existing deadlines, evidence integrity, confidence thresholds, session isolation, authorization, quotas and three protected demonstration reserves remain enforced. Arbitrary SQL, code execution and remediation are outside the investigator's tool set.

[Master technical blueprint](docs/PHASE_00_MASTER_TECHNICAL_BLUEPRINT.md) · [Design](docs/LEVEL1_DESIGN.md) · [Detailed acceptance and remediation history](docs/PHASE_09D_ACCEPTANCE_REPORT.md) · [Consolidated completion](docs/LEVEL1_COMPLETION_REPORT.md) · [Owner development controls](docs/OWNER_DEVELOPMENT.md)

Original source remains under the owner's existing rights. Dependencies retain their declared licenses. Owner licensing and organizer interpretation decisions remain recorded in the [submission guide](docs/LEVEL1_SUBMISSION.md). The submitted presentation and video are maintained separately.
