# Custodian — Read-Only Incident Intelligence & Approval-Gated Remediation

**Team Vibe** · Aritra Das · Dharaksh Kataria · Arnav Tandon  
**IIT Madras SHAASTRA 2027 — FedEx SMART Center Hackathon | Level 2 Final Submission**

Custodian turns an abnormal data-platform signal into an evidence-backed root-cause diagnosis, a proposed intervention and an engineering approval package. It combines bounded agentic investigation with deterministic host-side verification and human-controlled review.

> **Safety invariant:** Custodian is an advisor, never an operator. Source-system access is strictly read-only. Application metadata and review decisions are stored separately. Every proposed intervention remains `not_applied`; approval does not execute a change.

## Start here — judge quick links

| Deliverable | Access |
| --- | --- |
| Demo video | [Watch Level 2 demonstration](https://www.youtube.com/watch?v=tzQ3fJ87dlI) |
| Presentation | [Level 2 pitch deck](https://docs.google.com/presentation/d/1rtIlXemeg1tgvepPQKbgWhxnlMyUHErA/edit?usp=drive_link&ouid=117326738900204406275&rtpof=true&sd=true) |
| Hosted application | [Open Custodian](https://custodian-production-aa92298d.up.railway.app) |
| Retained native showcase | [Open investigation and remediation](https://custodian-production-aa92298d.up.railway.app/?investigation=c7f455af-1d29-4775-94ec-9b5f99a39733&tab=remediation) |
| Judge walkthrough | [Submission guide and artifact index](submission/level2/README.md) |
| Design document | [Level 2 design PDF](output/pdf/LEVEL2_DESIGN.pdf) |
| Genuine hosted approval package | [Sanitized revision 1 package](submission/evidence/reliability-sprint/final-level2-package.md) |
| Reasoning and execution evidence | [Hosted qualification trace](submission/evidence/reliability-sprint/final-level2-qualification.json) · [Evidence archive](submission/evidence/) |
| AI usage declaration | [Consolidated usage](docs/LEVEL2_USAGE.md) |
| Evaluation | [Evaluation results and limitations](docs/LEVEL2_EVALUATION.md) |
| Recorded fallback | [Retained genuine workflow](submission/evidence/level2-release/retained-genuine-workflow.webm) |
| Verified application CI | [7/7 mandatory jobs passed](https://github.com/dharaksh2807-svg/custodian/actions/runs/52285985582) |

**Recommended review order:** Watch the demo, open the retained showcase, inspect the RCA evidence and engineering package, then review the design and evaluation. Retained evidence can be reviewed without generating new model responses. Protected native exports and review actions require operator authentication; sanitized repository artifacts provide an alternative. Public sample discovery requires no import credential.

## From abnormal signal to engineering decision

| Stage | Capability |
| --- | --- |
| Observe and detect | Monitor 14 operational metrics using statistical baselines and durable incident records. |
| Investigate | Execute bounded, typed read-only tools over curated operational views or imported evidence. |
| Diagnose | Evaluate competing causes and verify causal claims against captured evidence; abstain when insufficient. |
| Recommend | Propose a targeted intervention that preserves authoritative requirements and unrelated safeguards. |
| Assess | Describe risks, impact, validation approach, rollback considerations and unresolved prerequisites. |
| Review | Create an immutable approval package; record approve, reject or request-investigation decisions in append-only history. |

No remediation execution path is provided. Validation and rollback plans are advisory unless separately verified by the responsible engineer.

## Demonstrated results

The following are genuine retained provider-backed executions, not claims of fresh execution on every visit.

| Workflow | Observed result |
| --- | --- |
| Native filtering incident | 30 unique eligible events, 20 outputs, 10 missing events, zero observed duplicates; filtering attributed to `normalize_transform`. |
| Hosted imported warehouse incident | Observed `replica_quorum = 1`, authoritative requirement 3; 43/43 captured configuration checks failed, while matched reachability checks passed. |
| Proposed intervention | Correct the actual producer quorum from 1 to 3 without weakening the authoritative requirement. |
| Hosted investigation and recommendation | 64.729 s RCA and 63.336 s recommendation, including provider recovery/repair in the recorded workflow. |
| Engineering review | Conditional readiness; immutable package and explicit unresolved prerequisites; no remediation applied. |

The native showcase also retains a genuine historical human decision requesting further investigation. The published warehouse package is revision 1; a later deterministic revision corrects rollback advice, without establishing a new provider-backed diagnosis. See the [qualification evidence](submission/evidence/reliability-sprint/) for provenance and limitations.

## Architecture and security

React / TypeScript / Vite · FastAPI / Pydantic · PostgreSQL 18 · Google Gen AI SDK · bounded Groq adapter.

- **Source isolation:** A dedicated reader role accesses curated `observe.*` views through parameterized SELECT tools and read-only transactions. Simulator writes and Custodian metadata writes are separated.
- **Evidence integrity:** Captured evidence, host verification, frozen recommendations and SHA-256-bound approval packages support traceable decisions.
- **Human control:** Approval decisions are append-only. Contract and database constraints enforce `not_applied`.
- **Untrusted inputs:** Sensitive values are masked, prompt-injection patterns are flagged, and tool, token, request and deadline budgets constrain investigation.
- **Portable incidents:** Structured evidence bundles support investigation beyond the native synthetic logistics simulator. See [portable evidence contract](docs/PORTABLE_EVIDENCE.md) and [examples](examples/portable/).

## Release status and limitations

Latest validated application/API release: [e417321](https://github.com/dharaksh2807-svg/custodian/commit/e417321e58d5bcf4b21d6d6cc1b60e3074970f94); simulator release: `db928e4`. The linked application CI passed all seven mandatory jobs. This documentation update does not change runtime code.

- Hosted native generation and automatic investigations are paused under storage and provider-budget safeguards. Judge-scoped readiness was reported available; full-system readiness was degraded. Retained workflows and recorded fallback are provided for review.
- Mapping and concurrent-fault attribution have improved in controlled regression tests; genuine autonomous qualification of those improvements remains incomplete.
- The later isolated five-case agent-authored blinded cohort achieved 5/5 outcome accuracy, 3/3 exact RCAs and 1/3 semantically correct actionable recommendations. An earlier six-case blinded cohort scored 0/6. These are separate cohorts, not a pooled accuracy estimate. External human-authored independent evaluation remains unexecuted.
- Evidence-strength scores are uncalibrated heuristics, not measured diagnostic accuracy. Engineering prerequisites, current state and rollback recoverability may remain unresolved.
- Shared operator/import capabilities do not establish individual engineer identity. Keep credentials private.

See [evaluation details](docs/LEVEL2_EVALUATION.md), [deployment and rollback report](docs/LEVEL2_FINAL_DEPLOYMENT_REPORT.md) and [R4 reliability report](docs/FINAL_RELIABILITY_SPRINT_REPORT.md). These reports retain their historical release scope.

## Reproduce locally

```sh
python3 scripts/setup_local.py
```

Fresh setup uses explicitly labeled mock mode without provider credentials. Follow [environment setup](docs/ENVIRONMENT_SETUP.md) for prerequisites, provider configuration and role isolation. Never commit credentials.

## Repository reading room

| Resource | Link |
| --- | --- |
| API contract | [OpenAPI specification](docs/openapi_v1.json) |
| Technical blueprint | [Architecture and implementation plan](docs/PHASE_00_MASTER_TECHNICAL_BLUEPRINT.md) |
| Level 1 evidence | [Judge gallery](submission/evidence/judge-gallery/README.md) |
| Level 2 artifacts | [Approval packages, traces and decisions](submission/level2/) |
| Historical evidence | [Evidence index](submission/evidence/README.md) |
| Current main CI | [GitHub Actions](https://github.com/dharaksh2807-svg/custodian/actions/workflows/ci.yml) |
| Third-party notices | [Notices](docs/THIRD_PARTY_NOTICES.md) |

**Custodian — Detect. Diagnose. Recommend. Review.**
