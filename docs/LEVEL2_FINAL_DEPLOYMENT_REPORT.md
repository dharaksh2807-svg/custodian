# Final Level 2 deployment and submission checkpoint

The subsequent [final reliability sprint](FINAL_RELIABILITY_SPRINT_REPORT.md) records restored genuine hosted generation and runtime `82652f8`. The dated deployment record below remains preserved.

27 December 2026 UTC. Continued directly on `main` from validated commit `653964ada49cad2fc589c3260839425455efa256` under the owner's final qualification and existing-environment deployment authorization.

## Disposition

The validated Level 2 application is deployed and protected by an exercised application rollback and a complete isolated database restore. Its retained genuine native workflow is inspectable in the deployed UI through an authenticated operator session. Public historical exports and a recording provide the submission fallback.

Fresh Gemini-backed qualification remains unavailable. Concurrent filtering, duplication and mapping received no new dispatch or acceptance credit. The checkpoint establishes deployed functionality over preserved genuine history. It supplies no fresh autonomous-generation or independent-evaluation acceptance.

[Live dashboard](https://custodian-production-aa92298d.up.railway.app) · [Deployed native workflow](https://custodian-production-aa92298d.up.railway.app/?investigation=c7f455af-1d29-4775-94ec-9b5f99a39733&tab=remediation) · [Credential-free workflow, exports and recording](../submission/evidence/level2-release/README.md)

## Release identity and deployment

| Item | Verified value |
| --- | --- |
| Runtime commit | `653964ada49cad2fc589c3260839425455efa256` |
| Mandatory runtime CI | Run `52122893300`, all seven jobs pass at that exact commit |
| Final API deployment | `c2b94c80-49c5-4e6a-b66a-5ffa5352d135`, successful image redeployment of the validated runtime after the rollback exercise |
| Migration deployment | `2f086f81-5ad8-49ba-8f5f-711abcab2378` |
| Simulator deployment | `f32cb68e-e107-4cf5-a718-3e3d91387e3c` |
| Existing environment | Railway project `4b61f38d-0ae2-472c-bdd3-5c9ffffefd4e`, production environment `4805898a-a7bb-4dde-a645-4725c34d1823` |
| Health and readiness | HTTP 200, runtime commit matches, metadata/source/freshness/simulator checks pass |

Application source code remains byte-identical to the validated runtime commit. This task's repository release records documentation and measured evidence. Its exact documentation-commit CI is checked after push and reported with the final response.

[Exact-runtime mandatory CI](https://github.com/dharaksh2807-svg/custodian/actions/runs/52122893300)

The existing offline migration launcher used `--preserve-credentials`. Source migrations now reach 007 and metadata migrations reach 017. The launcher passed 15 role/database isolation checks, reported 16 readable curated source views and zero source-reader write privileges. Existing history and credentials were retained.

## Deployment defects corrected

The simulator was stalled at 212,891,327 source bytes because its 280,000,000-byte operating ceiling retained a mandatory 67,108,864-byte reserve. The existing Railway volume measured 401.268736 MB of its existing 500 MB allocation. The source operating ceiling was adjusted to 300,000,000 bytes. The 64 MiB source reserve, 168-hour age admission, two-million-row ceiling, retained historical rows and physical volume allocation remain enforced. Simulation resumed and source freshness became healthy. The API reports the unchanged 4 GB architectural maximum. The deployed simulator enforces the lower 300 MB operating ceiling. Storage remains finite and admission will close safely when its limits are reached.

The original Railway launch command overwrote `GIT_COMMIT` with an empty `RAILWAY_GIT_COMMIT_SHA` during image-only redeployment and rollback. The first exercise reproduced an empty health revision while application readiness passed. The corrected command retains the configured validated revision when Railway omits source metadata.

```sh
sh -c 'GIT_COMMIT=${RAILWAY_GIT_COMMIT_SHA:-$GIT_COMMIT} exec uvicorn custodian.main:app --host 0.0.0.0 --port 8000 --workers 1'
```

Production Gemini's application ceiling was reduced from 20 to 18 to account conservatively for two same-project local operations. Production's previously absent operator credential was configured with the existing local operator capability without exposing its value. Native automatic investigations remain disabled after failed availability qualification. Explicit session-scoped judge execution retains its existing guards and provider availability limitations.

## Genuine workflow and human decision

The deployed case is genuine local execution `c7f455af-1d29-4775-94ec-9b5f99a39733`, originally queued on 26 December at 10:22:06 UTC. Its six captured tools and two genuine Gemini investigation operations support filtering in `normalize_transform`. Host confidence is 100/100 on an uncalibrated evidence-strength heuristic. Its genuine recommendation has two additional historical provider operations.

| Workflow stage | Measured deployed result |
| --- | --- |
| Abnormal signal and investigation | Original source-bound signal, immutable investigation, six captured tools and original trace preserved |
| Evidence-backed RCA | Selected host diagnosis `diagnosed`, filtering at `normalize_transform`, 100/100 heuristic |
| Recommendation | Grounded `recommend` disposition, original recommendation `6050125d-057d-4a3f-9e0c-08ac4cc489a7` |
| Risk and impact | Conditional assessment, ten risk dimensions, evidence-scoped populations |
| Validation and rollback | Nine validation steps, referenced rollback with recoverability unverified |
| Immutable package | `46c06773-3040-4996-9539-059b0e86ebf9`, digest `334c44430f7a8db45c34ffaaa311b1ed01388793449fb3f74c7e6b2add7d0c55` |
| Authenticated human decision | Actual retained runtime decision `582d7e82-bc53-41ac-a4f1-e4474ce8f950` requests further investigation |
| Execution boundary | Proposal, package and both historical decisions remain `not_applied` |

The historical deployment copy adds 67 metadata rows. Original IDs, timestamps, captured values, provider attribution and immutable hashes remain exact. Copying was tested twice against an isolated restore, then committed transactionally with full-row equality checks in production. The original two-decision chain includes an explicitly simulated authenticated test followed by the actual human send-back. The copy receives zero fresh qualification credit.

Actual human follow-up requires delivered-event eligibility, complete transformation SQL, missing-event identity reconciliation and rollback recoverability. The shared operator credential proves capability possession and provides no individual-engineer identity assurance.

The deployed decision endpoint was exercised by replaying that exact original human submission with its existing idempotency key. It returned HTTP 200 and the same immutable decision. The history remained two records. Unauthenticated submission returned 403. A conflicting payload under the same key returned 409. The agent appended zero new human decisions.

## Access and exports

- Public dashboard and sample workspace return HTTP 200. Both sample descriptors are available without an import credential.
- Unauthorized custom validation returns 403. Authorized custom validation returns 200 with `validated=true` and zero provider requests.
- Operator-authenticated package JSON and Markdown exports return 200 and preserve the package and decision-chain hashes. Unauthenticated export returns 403.
- Actual deployed browser inspection renders RCA, intervention, risk/impact, validation/rollback and human-review sections. Both export downloads contain the preserved human decision. The browser reports zero page errors.
- The recorded fallback shows this deployed historical workflow. It uses zero provider calls. Public sanitized exports and the original captured investigation trace accompany it.

Fresh sample/custom generation was not re-executed after failed provider availability. Public access and validation results do not establish successful fresh generation.

## Final provider reconciliation

The local and hosted default Gemini profiles use the same authorized credential and project scope. There was no profile or key transition.

| Measurement | Recorded result |
| --- | --- |
| New Gemini external operations | 5 across both ledgers |
| Local operations | 1 successful model lookup, 1 generation ReadTimeout |
| Hosted operations | 1 successful model lookup, 1 generation HTTP 503, 1 generation ReadTimeout |
| Successful new generations | 0 |
| Measured generation tokens | Unknown for failed operations |
| Conservative token accounting | 64,000 across the two ledgers |
| Combined daily Gemini usage | 5 of the retained 20-operation policy |
| Theoretical requests outside three demos | 12, additionally bounded by production's 18-operation cap and three hosted operations |
| Fresh verified generation capacity | Unavailable, hosted three-operation probe allowance exhausted |
| New Groq / Grok operations | 0 / 0 |
| Retained Groq ledger | 24/100 operations and 122,355/200,000 conservative tokens, 73 requests outside three demos |
| Retained Groq development token headroom | 53,645 after the existing 24,000-token demonstration provision |
| Demonstrations spent | 0, all three protected reserves retained |
| Independent evaluation | Remains exhausted at 14/14, zero new cases or credit |

Theoretical ledger headroom supplies no provider-availability assurance. Final concurrent filtering, duplication and mapping remain gated before dispatch. Earlier genuine failures and safe abstentions remain preserved. No additional provider attempt was made after the bounded final timeout.

## Rollback and data protection

The checkpoint contains private mode-0600 backups of both production databases, global role definitions and all four service configurations. The backup receipt records SHA-256 hashes. Both databases and roles restored successfully into an isolated local PostgreSQL 18 container. Original migrations and all 15 pre-existing production investigation records restored. Additive Level 2 schemas and the retained historical copy also passed isolated replay and idempotency checks.

A production application rollback was actually exercised after the launch correction. The validated checkpoint was `31b32a29-5be7-474a-9381-ae7cd9f61694`. Image-only exercise deployment `e7ac711c-396f-43f9-8fa6-cf133f3dd1de` was rolled back through Railway's rollback API, producing successful deployment `81292e3f-a1c6-4d83-9140-c5aecef64f34`. Health retained the exact runtime revision and readiness passed. Package export and the original human-decision idempotency checks passed again afterward.

The database was never restored over production. Future application recovery can reuse a retained validated deployment through Railway rollback. An isolated restore supplies the tested data-recovery artifact if an owner later needs database recovery. Credentials remain private. The temporary task SSH key was removed from Railway and its task-local private key was deleted after qualification.

## Verification and remaining limitations

Fresh local `make check` passes 661 backend/security tests, 22 frontend tests, Ruff, mypy, TypeScript, production build, contract drift and secret scanning. Focused PostgreSQL approval, assessment and remediation integration checks pass all 19 selected tests, with 286 deselected. Tests use deterministic provider fixtures and receive zero genuine-model or independent-evaluation credit.

The deployment blockers found in this task were source storage admission stalling freshness, absent native operator configuration and revision loss during rollback. Each received a measured correction. No application-source correction was required.

The remaining diagnostic limitations concern concurrent filtering/duplication/mapping selection and the prior frozen evaluation outcomes. Fresh Gemini generation availability remains a service limitation. Conditional recommendations retain unresolved engineering prerequisites, future validation remains unexecuted and rollback recoverability is unverified. The current human decision requests follow-up and grants no remediation endorsement.

Native automatic investigation remains paused at this checkpoint. The complete displayed native workflow uses preserved genuine history. The release does not establish a newly generated end-to-end production diagnosis under today's provider conditions. Submission preparation includes the deployed application and recorded fallback. Portal submission remains an owner action.

The original continuation remains PAUSED with its original identity, schedule and target thread. Historical tags, evidence and unrelated untracked proposal/presentation assets remain preserved.

[Machine-readable deployment evidence](evidence/level2-final-deployment.json)
