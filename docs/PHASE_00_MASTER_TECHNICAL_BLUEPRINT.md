# CUSTODIAN — Phase 00 master technical blueprint

**IITM FedEx SMART Center Hackathon | Self-Healing Platform**  
**Revision:** 1.0 — 19 December 2026 (IST)  
**Status:** Phase 00 technical design complete; release to Phase 01 conditional (PARTIAL).  
**Owner:** Dharaksh Kataria; single developer and GitHub manager.  
**Deadline:** 24 December 2026, 18:00 IST internal; 23:59 IST planned official Level 1 cutoff (verify in registered portal).  
**Scope:** Level 1 first. Level 2 only after qualification. No implementation, repository creation, deployment or external resource creation occurred in Phase 00.

## How to use this blueprint

This is the implementation contract, not a claim of a completed system. All tables, API contracts, budgets and thresholds below are designs to implement and test. It supersedes proposed technical details that conflict with it, but not organizer rules. The current master prompt, the latest **Custodian_Hackathon_Team_Tracker_Single_Developer.xlsx** (19 December), the startup context, and the organizer's public listing were consulted. Tracker IDs are preserved in Section O. The tracker is not edited by this document. If an organizer requirement conflicts with the plan, the organizer requirement wins and the phase gate must be revised.

**One project. Two objectives. Hackathon first, startup second.**

Owner requirements reconciliation, 21 December 2026 IST, 20 December UTC. The complete detailed statement supplied by the owner is preserved verbatim in `docs/HACKATHON_PROBLEM_STATEMENT.md` with independently unauthenticated provenance. It supplements the public-source summary originally used here. `docs/REQUIREMENTS_RECONCILIATION.md` maps its detailed obligations to actual code and evidence, identifies material Level 1 gaps and records unresolved level-split/interface questions. Owner review is required before additional implementation changes Phase 05 scope. The proposed 300/60 investigation budget remains a review recommendation. Existing approved budget ceilings and phase gates continue to apply. Only the explicitly approved operational retention amendment below is implemented in this task.

### Consolidated owner amendment, 22 December 2026

The owner authorizes completion of the remaining Level 1 prerequisites, requirements
reconciliation, Phase 06 and Phases 07–10 through submission preparation. Use connected
vertical slices and the established evidence/security gates. The typed contract extension
adds simulator-owned expected-schema and observed-population records through an additive
migration and a bounded SELECT-only tool. Previous manifests and source-origin proof must
remain traceable. Historical observations are never backfilled with invented contract facts.
Portable snapshot formats are owner-defined assumptions until an organizer interface is
confirmed. Existing request, token, 300/60, tool, quota and storage safeguards remain in force.
Eight additional external operations are authorized in aggregate for T02 qualification,
with all three protected demo requests preserved. The original continuation stays PAUSED.
Level 2, paid provisioning, extra agents, destructive resets, external submission and access
changes remain outside this authorization. This amendment records scope authorization,
while release and coverage claims require actual qualification.

### Executive decision

Build one runnable, local-first incident-investigation application for a continuously operating synthetic logistics data pipeline named **LogiFlow**. A real detector consumes observed metrics; a bounded Gemini tool-calling agent autonomously investigates using read-only typed queries; a deterministic evidence validator evaluates claims; the dashboard exposes the actual evidence, causal chain, alternatives, limitations, severity, confidence score and investigation trace. Provide one-command setup and independent evaluation. No remediation or production changes.

Private GitHub repository, one primary branch `main`, one implementation agent at a time. Dharaksh owns all code edits and pushes. No pull requests or parallel code branches in normal workflow. Commit/push only after a local phase gate passes; confirm CI after each push. A rollback is a new revert commit, never a destructive force push.

**Biggest concern:** it is already December 19. The tracker currently shows 33 Level 1 tasks (28 P0), no completed items, and 50 estimated leader hours. Its December 17–19 implementation milestones are stale given a greenfield start. Compress the scope, not safety or evidentiary integrity. P0 is roughly 42 tracker hours before contingency; P1 approximately 8 hours. Do not assume all P1 ships.

---

# A. Problem statement, official requirements and success criteria

## A1. Problem

When a data platform's output suddenly drops, duplicates, becomes invalid, arrives late, or fails to process, an engineer often must manually inspect upstream/downstream metrics, database counts, logs, recent changes and dependencies. Custodian receives an abnormal **observed** signal, decides whether it represents an incident, locates the failure domain and component, investigates plausible causes, explains the causal chain with traceable evidence, and reports uncertainty without making changes to any investigated system.

The demonstration is about data reliability, not shipment tracking as an end-user logistics app. LogiFlow is an example monitored system; Custodian's query and investigation interfaces are reusable.

## A2. Official versus internal

The organizer listing [S1] was retrieved on 19 December. It establishes these requirements (paraphrased):

| Category | Organizer requirement | Proposed implementation / proof |
|---|---|---|
| Level 1 | AI workflow observing a live data platform, detecting and investigating abnormalities, diagnosing cause with evidence and confidence; read-only | Genuine live LogiFlow, normal and fault runs, tool-selected investigation, evidence records, protected monitored DB |
| Detection | Distinguish actual incidents from false alarms; classify domain and severity | Deterministic detector and contextual classification, false alarm and healthy-case tests |
| Investigation | Form hypotheses, gather evidence, reconstruct timeline and trace dependencies | Typed tools, observed logs/metrics/versions, causal chain and alternatives |
| Diagnosis | Explain what happened, where, why and cite retrieved evidence | Structured diagnosis with source IDs, causal links, observed facts, uncertainties |
| Generalization | No hard-coded known incident answers; judges review code and exercise hidden cases | Variable parameters, generic tool contracts, independent held-out cases, abstain on novel or unavailable evidence |
| Security | Read-only against all investigated systems; logs/data are not instructions; mask sensitive values | DB grants, fixed SQL tools, input/output validation, redaction, injection tests, no mutation tool |
| Uncertainty | Weak evidence must be reported along with missing evidence | Explicit inconclusive outcome and low confidence; contradiction penalties |
| Reproducibility | Document model versions, prompts, seeds, configuration and permitted open source | Lockfiles, versioned prompt, scenario/seed metadata; usage declaration, attribution |
| Level 1 submission | GitHub repo link + presentation link | Judge-access test, working app, presentation and receipt |
| General deliverables | Source with README and one-command setup, design document up to 4 pages, incident traces, usage declaration, live demo; structured/human-readable approval packages for complete solution | Include README, ≤4-page design PDF, trace/export examples, usage totals and demo preparation at Level 1; approval package specifically scoped to Level 2 |
| Level 2 | Retain Level 1; remediation recommendation incl. risk, impact, validation and rollback; approval package; live demo | Future recommendation-only engine and approve/reject/send-back record; never execute |
| Final | On-site final 5 January 2027, final statement released at venue | Check qualification, travel and venue requirements separately |

Published registration is free, team size 2–4, registration cutoff **19 Dec 2026 23:59 IST**. The current user/team schedule specifies Level 1 Dec 17–24 (submission Dec 24 23:59) and conditional Level 2 Dec 25–29 (Dec 29 23:59; internal 18:00). The public listing retrieved did not expose those exact round-open/close timestamps or private-repo access format. Treat them as working deadlines, not independently verified official dates; confirm registered dashboard or organizer communications. The January 5 final is distinct from the conditional December Level 2 period. No claim about judging weights, hidden input format, FedEx-provided data, or permitted replay is made without organizer confirmation.

**Immediate blocker:** verify the team is actually registered before tonight's deadline. No need to wait for Phase 01 to check that. Confirm all three members are eligible and genuinely contributing. The team-size rule does not say every teammate must write code; a sole developer plus real non-coding contributions is a reasonable division, but check any team-contribution or IP terms. A private repository is fine for development; it is not automatically a valid judge submission. Confirm private repo acceptance and grant the organizer's required access or follow the submission visibility rule. Do not share credentials or impersonate teammate contributions.

## A3. Functional P0 requirements (test IDs)

| ID | Requirement | Test evidence |
|---|---|---|
| FR01 | Continuous source events, actual pipeline processing and computed metrics (not prerecorded outages) | Two successive batches with independently verified source/target counts |
| FR02 | Normal/surge and abnormal signal classification, severity and failure domain | T06 and incident run traces; classification based on rates and materiality |
| FR03 | Autonomous investigation from signal only, no human root-cause hints, runtime function calls | T01–T05, call trace, actual query outcomes |
| FR04 | One reusable set of tools: counts, run/log, metric, quality, versions and dependencies | Contract/unit tests and varied cases |
| FR05 | Distinct diagnosis, supporting and contradicting evidence, ordered causal chain and missing evidence | Evidence validation test and independent rubric |
| FR06 | Inconclusive or dismissed pathways; never fill gaps with invented evidence | T07, provider outage tests |
| FR07 | Persist incidents, bounded investigation state, source references, audit trace and usage | Restart and trace export tests |
| FR08 | Five mechanisms represented from tracker: transformation error, schema mismatch, API throttling, duplicate intake, silent corruption; normal surge | Real faults in generator/pipeline, not labels; T01–T06 |
| FR09 | Dashboard showing monitoring, incidents, evidence, timeline, alternatives, uncertainty, dependencies | T10/T11 or corresponding UI checks; automatic refresh |
| FR10 | Investigator read-only; no remediation, no arbitrary SQL/shell/network tools | T08/T09, role denial and source checksum |
| FR11 | Repeatable installation, demo and benchmark | T11 fresh second-machine run |
| FR12 | Export machine-readable diagnosis and readable report/trace, model/tool usage and versions | Export validates against schema; presentation evidence |

## A4. Non-functional and explicit boundaries

- Reproducibility: fixed seeds, deterministic synthetic clock, input version, commit SHA and pinned dependencies; model outputs may vary. Do not claim deterministic LLM inference.
- Bound analysis to one active job, ≤8 provider requests and ≤12 tool calls, ≤90 s job wall time, ≤2 s per SQL query, ≤200 returned aggregate/detail rows, ≤20 log rows per request. These are initial limits, tune downward to real quota; endpoint health remains responsive.
- Evidence claims must be anchored; no write-capable agent credentials; test using an actual DB role, not only mocks.
- Target user is an engineer in the demo. Localhost by default, no public production deployment requirement verified. No payment, auth product, multitenancy, RAG/vector DB, telemetry vendor SDK, model training, arbitrary SQL generation, cloud infrastructure mutations, ticketing, chat, mobile native app, real customer data or web scraping.
- No separate marketing site or hosted persistent always-on simulator needed unless organizer explicitly requires it.
- Initial acceptance targets in §L are internal quality gates, not official scoring criteria or existing results.
- Confirm synthetic platform eligibility, acceptable live-demo mechanism and hidden judge incident data interface before investing heavily. If organizer supplies an actual connector/data contract, prioritize an adapter under the existing tools before UI polish.

# B. Product strategy and differentiation

**Value proposition:** an incident handoff that is independently inspectable: signal → tool actions → actual observations → candidate causes → verified causal explanation or inability to conclude. The operator can reproduce the basis of a report rather than accept an LLM narrative.

Primary users: data/on-call engineers, analytics platform teams and logistics operations engineers responsible for pipelines. Example: delivery-status mart undercounts shipments after a transformation change. Investigation compares upstream raw events, processed output, rejects, run status, changes and affected downstream component, then cites real records.

Existing approaches: threshold alerts and dashboards signal symptoms but may require manual correlation; rule-based RCA is predictable but brittle to previously unseen combinations; generic LLM chat can summarize imported text but lacks durable provenance or permission isolation. There is strong competition, not a proven market gap. Datadog Bits investigations already combine telemetry and hypothesis testing, and can return inconclusive findings [S2]. Sentry Seer combines code and telemetry for diagnosis [S3]. Dynatrace applies causal topology and anomaly correlation [S4]. Custodian should not claim to invent autonomous RCA, causal topology or evidence-backed conclusions.

**Differentiate for this contest:** demonstrate actual runnable data faults, tool-selected evidence rather than a canned incident script, deterministic evidence contracts, a negative-control demand surge, blind evaluation, and explicit read-only proof. P1 replay tests counterfactual changes on identical inputs; it is a meaningful portfolio contribution if correctly isolated, not a magic proof of causation. A bounded challenger is worthwhile only if it catches real unsupported diagnoses. A full dependency graph product or general observability suite is not necessary.

| Priority | Final scope |
|---|---|
| P0 (mandatory/internal baseline) | Live generation and genuine transform; 5 tracker fault mechanisms; 2 distinct genuine diagnosis proofs before UI; healthy surge; evidence-based bounded agent; classification/domain/severity; basic dependency path, timeline, alternatives, missing evidence; deterministic confidence; read-only grants and no arbitrary SQL; minimal dashboard, one-command setup, independent tests, docs and submission |
| P1 (optional, in order) | Immutable input snapshot + version support and DuckDB Time Machine replay; more robust second-pass Devil's Advocate using additional targeted retrieval; richer dependency visualization; additional benchmark cases |
| Post-hackathon | Real connector adapters and customer interviews; calibrate confidence on representative data; richer telemetry, multi-tenant isolation, authentication, operational SLOs, commercial/IP validation; only then any SaaS beta |
| Remove/defer | Extra pages, animation, chatbot/RAG, cloud deployment by default, advanced scheduling, Kafka, Redis, Kubernetes, model fine-tuning, continuous high-frequency LLM calls, billing, remote auto-remediation |

Feasibility: the constrained P0 architecture is achievable with AI assistance if uninterrupted work and quota are available. A reliable general enterprise product is not; hidden cases, limited observability, model errors and synthetic-to-real transfer remain major uncertainties. No commercial demand or defensible moat has been proven; future customer validation and IP permissions are necessary.

# C. Final technology stack

One stack, not multiple implementations. Exact patch versions and dependency hashes must be locked in Phase 01 following a clean test on Apple Silicon and CI Linux. Select maintained compatible releases, not automatically latest major versions. The proposed Node 22.x ≥22.12 meets Vite documented requirement [S5]; use Python 3.12 and PostgreSQL 18 as deliberately stable major baselines (verify image and packages on target machine).

| Layer | Selected | Why / boundary |
|---|---|---|
| Frontend | React + TypeScript + Vite, Node 22 LTS line | Familiar, compiled static assets; strict typing, single SPA |
| UI | Tailwind CSS, small shadcn/ui component subset (button/card/tabs/table/badge/dialog) [S6], CSS/SVG sparkline | Readable, accessible, no heavy graph/chart framework required |
| Backend | Python 3.12, FastAPI, Pydantic v2, Uvicorn, psycopg 3 + bounded connections; one API worker | Schema validation/OpenAPI; Python fit for data and tooling; no distributed worker service |
| Database | PostgreSQL 18, two logical databases in one local instance | Actual SQL pipeline; separate source and app metadata; privilege boundary |
| Migrations | Ordered versioned SQL migrations + runner ledger, psycopg parameter binding | Avoid ORM/migration complexity; reproduce roles, schemas, constraints; no raw SQL from model |
| AI | Google Gen AI Python SDK, Gemini Developer API, model default `gemini-helium` | Manual function-call loop, provider adapter, actual model ID set from smoke test. Official docs demonstrate this model's function calling [S7] and indicate free tier [S8]. Do not confuse Google AI subscription or coding agent access with API entitlement. |
| Replay P1 only | DuckDB embedded in separate constrained replay process, fixed vetted SQL | Portable analytical snapshots; not needed for live pipeline; never run model-produced SQL [S10] |
| Testing | Pytest for logic/DB; Vitest for frontend logic; Playwright Chromium for minimal browser integration | No real provider requests in CI; live smoke and held-out tests opt-in |
| Packaging | Docker Compose; one multi-stage API image serving built frontend, separate simulator service and PostgreSQL container, optional replay container | One command startup; resource and network separation; no paid service by default |
| CI | GitHub Actions on main, Linux standard runner; same local gates | Private repo uses account allowance; disable unnecessary jobs, avoid paid usage [S13] |

Use FastAPI Docker guidance [S11], official DB privilege and client settings [S9], Vitest/Playwright [S12]. Do not add an agent framework: a short orchestration state machine is easier to inspect, cap and test. No vector engine or ML training. Lightweight SQL aggregation and Python robust statistics suffice.

**Model gate:** user must have AI Studio access and an eligible API project. Phase 01 smoke test confirms actual model ID, structured function request → tool result → final structured reply, account-specific RPM/TPM/RPD, response usage and timeout behavior. If default inaccessible, choose one available free function-capable Gemini model (e.g. `gemini-4-hydrogen` only if validated) and lock it; do not build parallel model frameworks or select dynamically per incident. Rate limits vary by project/model [S8]. Mock provider for tests is clearly labeled, not proof of working AI.

# D. Architecture and data flow

## D1. System and trust boundary

```mermaid
flowchart LR
  subgraph MON["Monitored system: LogiFlow"]
    GEN["Simulator + actual pipeline\nwriter credentials only"] --> RAW["logiflow DB\nraw intake"]
    RAW --> TR["validate / transform / dedup"]
    TR --> MART["tracking mart"]
    GEN --> OBS["runs / logs / metrics / changes"]
    TR --> OBS
  end
  subgraph CUST["Custodian (single modular API process)"]
    DET["Detector + job coordinator"]
    TOOL["Typed read-only query adapters"]
    AG["Bounded investigation agent"]
    EVI["Evidence verifier / score"]
    API["REST API + built SPA"]
    DET --> AG
    AG --> TOOL
    TOOL --> AG
    AG --> EVI
    EVI --> API
  end
  OBS -->|"bounded SELECT"| TOOL
  RAW -->|"curated view SELECT"| TOOL
  MART -->|"curated view SELECT"| TOOL
  TOOL --> DET
  AG <-->|"sanitized tool calls / results"| GEM["Gemini API"]
  DET --> META["custodian DB\napp-owned data"]
  AG --> META
  EVI --> META
  API --> META
  BROWSER["Engineer"] <-->|"localhost HTTP, polling"| API
  EVAL["Evaluator CLI\nseparate private case labels"] -->|"fault control, simulator only"| GEN
  EVAL -->|"read output / compare privately"| API
```

Monitored DB is never modified by the agent or API path. Simulator is an independent process, with no shared write secret, no exposed control endpoint, no accessible ground-truth mount. Metadata writes are only to the separate app-owned database and are not remediation. A separate owner/bootstrap credential runs migrations then exits. Gemini receives only curated, sanitized, bounded data; no direct database, filesystem or shell access. If hosting becomes necessary, keep this isolation; no public injector.

## D2. Components

- Simulator: timestamped raw events + independent source API observations; pluggable control profile and version changes. Append observations and process a batch every 30 seconds, with transactions.
- Read adapter: parameterized query registry per tool over curated views, validates entity IDs/window/limits, redacts and canonicalizes results, reader-only pool.
- Monitor: periodically checks finalized windows, computes baselines, classifies real signals vs suppressed/noisy cases, creates deduplicated signal and incident. It is not an LLM.
- Coordinator: persisted queue and one async runner. Claims a pending job atomically in metadata DB, tracks budget and status, signals UI immediately. A single background task on startup, blocks duplicate active jobs; mark interrupted jobs and support explicit fresh retry. Network calls run outside request loop and DB transactions.
- Agent: one Gemini provider adapter, per-investigation context, typed tools, bounded conversation; no direct connection object exposed to model. Collects facts, hypotheses and evidence links. Produces an output draft.
- Evidence engine: stores source metadata and sanitized results, validates structured claims, distinct independent observations and graph/time consistency, computes score and abstention.
- API: read monitoring/incident data and app metadata, enqueue/retry investigation explicitly; no monitored write routes. JSON report and trace.
- UI: polling over API, not directly to DB or model; one SPA.
- Evaluator: separate machine or local private directory; only retrieves reports and runs simulator cases with private labels; bypasses neither evidence validation nor actual pipeline. P1 replay uses read-only snapshot with no source secrets.

## D3. Sequence diagram

```mermaid
sequenceDiagram
    participant S as LogiFlow simulator
    participant P as Monitored PostgreSQL
    participant D as Detector
    participant M as Custodian metadata
    participant A as Agent coordinator
    participant G as Gemini
    participant T as Tool gateway
    participant V as Verifier
    participant U as UI
    S->>P: Insert raw events, transform, append metrics/observations
    D->>P: SELECT finalized metric windows via reader
    D->>M: Save signal/classification + queued incident (dedup)
    A->>M: Claim job, persist running state and budget
    A->>G: Signal, context and function declarations
    loop Within bounded budget
        G-->>A: Typed requested function + arguments
        A->>T: Validate and execute approved call
        T->>P: Parameterized bounded SELECT, read-only
        P-->>T: Actual rows / aggregates or explicit error
        T->>M: Persist sanitized fact/result + evidence ID
        T-->>A: Evidence ID, structured values, completeness
        A->>G: Function results and limited context
    end
    G-->>A: Structured candidate hypotheses and claims
    A->>V: Draft + evidence ledger
    V->>M: Validate links, score, persist terminal outcome
    U->>M: Poll via API (never directly)
    M-->>U: Status, report, evidence, uncertainty, trace
```

Terminal decision can be false alarm at precheck (with supporting data), diagnosed, inconclusive, or failed/aborted. A failed provider does not imply false alarm. For a real anomaly, auto-start investigation subject to rate/global cap; queue excess signals; no manual cause selection. Display queue/source freshness.

## D4. Operational timing

Generate every 5 s; process finalized 30 s windows, allow 5 s watermark grace; detector polls every 5 s. Preseed ≥12 consistent historical 30 s windows with the same normal generator; no 6-minute demo startup wait. Use monotonic logical simulation clock/UTC anchored at run start, with aligned UTC bucket boundaries; record event-time and ingestion-time separately. In real live run lag is observed against the logical clock. Replay uses fixed seed and anchor. Hold out late arriving events as a measured condition rather than rewriting finalized windows silently. UI polls active job state every 2 s and dashboard every 5 s, escalating to 10 s on network errors.

Failure handling: no source connection → stale indicator and no invented readings; DB failures produce explicit tool errors and bounded retries. Model 429/timeout → backoff and eventual inconclusive/provider-unavailable outcome. API restart → mark running jobs interrupted, retry as new investigation with new ID. App metadata outage is readiness failure. Simulator failure → stale data, no fake healthy status. All logs redacted and clocked.

# E. LogiFlow live synthetic data design

**Disclosure on UI and docs:** entirely synthetic logistics telemetry, designed for this hackathon. Not affiliated data, not proprietary FedEx records, no real people, addresses or customer identifiers.

## E1. Entities and processing

Shipments travel through a source stream of tracking scans (created/picked_up/in_transit/at_hub/out_for_delivery/delivered). Hubs are synthetic identifiers and route/leg context. Carrier source API returns event payloads with contract versions; the source API simulator has actual throttled attempts and observable status/latency. Each 30 s batch fetches posted raw events via generator, runs normalization and data checks, then appends valid normalized events and materialized per-shipment delivery summary. Upstream raw count should predict accepted + rejected + duplicates + unapplied/backlogged events. Duplicate submissions preserve intake IDs but repeat event_id. Valid contract statuses are normalized from approved mappings. Downstream mart keeps one row per shipment, latest accepted event **by event time then ingestion sequence**; late scans cannot move terminal delivered status backward. Batch records report actual input, output, rejection, dedup and backlog counts.

Operating scale (original design): roughly 25–40 shipments per 30 s window and 60–100 events/window varied by seed (120–200 events/min; default cap ~200/min). Seed ~1,000 raw events. The original retention bounds were 100,000 raw events/24 h and a target DB footprint under 200 MB. The explicit owner amendment below supersedes the row and storage bounds. Every generated event links to a known synthetic shipment and hub; unknown IDs are deliberate rejected contract cases, never orphan FKs in validated tables. Arrival time ≥ event time, status progression rules, unique normalized event IDs. Count reconciliation and data quality checks derive from actual rows, not fake metric constants. Normal demand variation is correlated with shipment arrival rates, hub throughput and request counts.

Owner capacity amendment, 21 December 2026 IST, 20 December UTC. The owner explicitly authorizes a maximum of 2,000,000 source rows and a decimal 4,000,000,000-byte source-database operating ceiling. Both defaults and validation maxima use these values. The simulator checks allocated source-database size before seeding, intake and each processing window, stopping with 64 MiB of allocation headroom. Capacity warnings begin at 80% and become critical at 90%. Row admission includes queued events and the proposed tick under the existing single-writer lock. Storage-probe errors fail closed. Source tables, indexes and TOAST count toward the database meter. PostgreSQL WAL, temporary files and the separate metadata database require independent operational inspection. This admission ceiling has no filesystem-quota authority over other processes. All historical evidence and rows remain retained. The existing 24-logical-hour retention guard and its 1–168-hour validation range require separate owner authorization for any change. Recovery changes belong to Phase 04, with all Phase 05 files excluded from that release. See `docs/SIMULATOR_HEALTH_RECOVERY.md` for measured recovery and limitations.

Components and directed dependency (upstream → downstream):
```
source_api → raw_ingest → contract_validate → normalize_transform → tracking_mart
                          ↓                    ↓                      ↓
                       reject_metrics        run_log               SLA/freshness
```
A component registry records edge validity intervals so investigations can trace the actual graph at the signal time.

Owner retention amendment, 21 December 2026 IST, 20 December UTC. The owner explicitly extends the retention-age admission horizon from 24 to 168 logical hours within the existing 1–168-hour validation bounds. `SOURCE_RETENTION_HOURS` and the simulator default now use 168. The comparison against the oldest retained raw ingestion timestamp remains active and stops admission at the horizon. Historical records remain retained. The two-million-row ceiling, decimal four-billion-byte source-database admission ceiling, 64 MiB reserve and 80%/90% capacity warnings continue to apply independently. Logical simulation age differs from wall-clock age and fresh processing timestamps. Projections through the December 24 planning deadline must state cadence and growth assumptions. The earlier capacity amendment's 24-hour provision is superseded by this explicit authorization.

## E2. Generator and faults

Simulator uses a seeded PRNG, explicit logical clock, deterministic UUIDs (namespace for run + sequence), and a per-run namespace. Generate normal data, version changes and faults only through simulator/evaluator process; the pipeline performs real SQL and validation. No fault type/id, labels, or debug text like "injected SQL bug" appears in monitored data/views/model context. Operational messages such as a genuine constraint error, status 429, real version identifier or rejection reason may be visible; not ground-truth shortcuts. Keep transformation source artifact hash and sanitized diff, not synthetic root-cause label.

| Fault class / tracker test | Real mechanism | Observed consequences (computed) | Candidate competing explanations |
|---|---|---|---|
| T01 SQL transformation | Select a changed allowlisted transformation implementation that filters an otherwise valid status/category; version record stores actual diff | Raw intake normal, validated events present, output fewer rows, run version changes, downstream completeness decreases; no fabricated failure log | Schema reject, legitimate demand drop |
| T02 Schema mismatch | A source contract/payload field changes type/name or required field missing; validator expects prior contract | Actual validation rejects, malformed-field counters, input-output divergence; source version and contract log | Ingestion throttling, transform bug |
| T03 API rate limit | Source API simulator enforces per-window token/request bucket, returns 429 on excess; retries bounded | Real recorded 429 attempts, growing backlog, low intake/downstream delay | Normal load, DB connectivity |
| T04 Duplicate records | Resend prior event IDs with different intake IDs; for the real incident variant run a changed intermediate aggregation joining intake rows by event_id before dedup, inflating mart window count while final normalized sink uniqueness remains enforced; also test clean-dedup control | Duplicate ratio from raw; invariant tests identify whether accepted dedup preserves target or duplication corrupts output/staging; if fully mitigated, classify false alarm/degraded rather than insist RCA | Genuine extra shipment volume, duplicated mart join |
| T05 Silent corruption | Allow valid-looking but semantically wrong source status mapping (e.g., inconsistent terminal versus scan sequence) or actual mapping regression | Pipeline may succeed; quality invariant violations and conflicting scan order/status, incorrect mart result | Late-arriving scan, source contract issue |
| T06 Normal demand surge | Increase arrival rate and request attempts within capacity; valid throughput and SLA proportion scale | Volume spikes but completeness, error rate, freshness, dedup normal; no real incident | Throttling if capacity breached (then real incident) |
| T07 Missing evidence | Independent evaluation removes/unavailable relevant log or version source via an adapter fixture or incomplete generated observations, never changes expected label into prompt | Failure symptom but cannot triangulate cause; must express unknown/missing | Multiple plausible alternatives |

Prioritize T01/T02 first. Add T03–T05 by Phase 03/07 gate; if time scarce keep mechanisms simple but truly executed. Fault timing, component, intensity, version UUID and seed vary. Include unseen compositions such as intermittent throttling plus demand surge and schema mismatch at a different component; never write an explicit "if scenario=X then cause=Y" diagnosis lookup.

Fault injection is a CLI command in the isolated simulator/evaluation process (operator only). For demos use two reproducible profiles, display only the abnormal signal to agent. Human controls start simulator/trigger fault, not diagnosis. The hidden evaluation labels reside in teammate-owned off-runtime case manifest: case_id, seed, intended actual intervention, expected root component/mechanism, expected observed evidence, permitted alternatives and acceptance rubric. Only evaluator sees truth mapping; public demo docs may disclose sample cases but agent context never receives mapping. Repo may include generic generator mechanism implementations, not private case IDs, answer keys or hidden seeds. Independent evaluator compares actual observed intervention/metrics to cause, not label alone.

# F. Logical database architecture

Two PostgreSQL databases in one instance for deployment simplicity. IDs UUID unless noted; UTC timestamps `timestamptz`; `jsonb` for controlled structured payloads; numeric ratios double precision with finite/range checks; counts integer ≥0. All fields NOT NULL unless marked ?. PK implies unique. All table names and field types below form the Phase 02 migration contract. DB connection and migrations create dedicated roles; application never has ownership on monitored objects.

## F1. Monitored database: logiflow; schema data (source tables, append observations)

Maintain an owner-only schema_migrations(version text PK, checksum char(64), applied_at timestamptz) ledger in each logical database; it is not included in observe views. The custodian database exposes its own ledger only to migrations.

| Table | Fields and key/constraint details | Required indexes |
|---|---|---|
| simulation_runs | run_id uuid PK; seed bigint; anchor_at timestamptz; started_at timestamptz; ended_at? timestamptz; dataset_version text; status text CHECK running/stopped | started_at desc |
| hubs | hub_id text PK; name text; region text (synthetic) | PK |
| shipments | shipment_id uuid PK; run_id uuid FK simulation_runs; origin_hub text FK hubs; destination_hub text FK hubs; created_at timestamptz; promised_at timestamptz CHECK ≥ created_at; service_level text CHECK standard/express; synthetic_route text | (run_id,created_at); origin/destination |
| components | component_id text PK; domain text; display_name text; kind text CHECK source/pipeline/store/metric; active bool | domain |
| dependency_edges | edge_id uuid PK; upstream_id text FK components; downstream_id text FK components; valid_from timestamptz; valid_to? timestamptz; relation text; CHECK upstream ≠ downstream and valid_to > valid_from; unique upstream/downstream/valid_from | (upstream_id,valid_from), (downstream_id,valid_from) |
| artifacts | artifact_id uuid PK; component_id text FK; artifact_kind text CHECK contract/transform/config; version text; sha256 char(64); sanitized_diff? text; approved_sql_key? text (read-only registry key, not free SQL); unique(component_id,version,artifact_kind); created_at timestamptz | (component_id,created_at) |
| changes | change_id uuid PK; run_id uuid FK; component_id text FK; previous_artifact_id? uuid FK artifacts; artifact_id uuid FK artifacts; effective_at timestamptz; description text (ordinary safe change message) | (run_id,component_id,effective_at) |
| raw_tracking_events | intake_id uuid PK; run_id uuid FK; event_id uuid (nonunique intentionally); claimed_shipment_ref text; claimed_hub_ref text; event_at timestamptz; ingested_at timestamptz CHECK ≥ event_at; source_version text; payload jsonb; source_sequence bigint; UNIQUE(run_id,source_sequence); no FK for claimed refs, because invalid source records must be capturable | (run_id,ingested_at), (run_id,event_id), (run_id,claimed_shipment_ref) |
| source_requests | request_id uuid PK; run_id uuid FK; component_id text FK; occurred_at timestamptz; status_code int CHECK 100..599; latency_ms int CHECK ≥0; attempted_count int ≥0; returned_count int ≥0; retry_no int ≥0; error_code? text | (run_id,component_id,occurred_at) |
| pipeline_runs | pipeline_run_id uuid PK; run_id uuid FK; component_id text FK; artifact_id uuid FK; bucket_start timestamptz; bucket_end timestamptz CHECK > start; started_at timestamptz; finished_at? timestamptz; status text CHECK running/succeeded/partial/failed; input_count int; output_count int; rejected_count int; duplicate_count int; backlog_count int; duration_ms? int; UNIQUE(run_id,component_id,bucket_start) | (run_id,component_id,bucket_start desc), status |
| validation_results | validation_id uuid PK; run_id uuid FK; pipeline_run_id uuid FK; intake_id uuid FK raw; rule_code text; outcome text CHECK accept/reject/warn; detail_code? text; observed_at timestamptz; unique(pipeline_run_id,intake_id,rule_code) | (run_id,observed_at), (pipeline_run_id,outcome) |
| normalized_events | normalized_id uuid PK; run_id uuid FK; event_id uuid; intake_id uuid FK raw UNIQUE; shipment_id uuid FK shipments; hub_id text FK hubs; pipeline_run_id uuid FK pipeline_runs; event_at timestamptz; normalized_status text CHECK enumerated canonical statuses; processed_at timestamptz; UNIQUE(run_id,event_id); when demonstrating duplicate downstream fault, use duplicated stage/output joins, not violation of this invariant | (run_id,shipment_id,event_at), (pipeline_run_id) |
| mart_shipment_status | shipment_id uuid PK FK shipments; run_id uuid FK; last_normalized_id uuid FK normalized; current_status text canonical CHECK; event_at timestamptz; updated_at timestamptz; pipeline_run_id uuid FK pipeline_runs; delivered_at? timestamptz; is_late bool | (run_id,current_status), (run_id,updated_at) |
| mart_window_stats | stat_id uuid PK; run_id uuid FK; pipeline_run_id uuid FK; component_id text FK; bucket_start timestamptz; output_rows int; distinct_shipments int; invalid_sequence_count int; expected_eligible_count int; payload_hash char(64); UNIQUE(run_id,component_id,bucket_start) | (run_id,bucket_start) |
| logs | log_id uuid PK; run_id uuid FK; component_id text FK; pipeline_run_id? uuid FK; occurred_at timestamptz; level text CHECK info/warn/error; event_code text; message text; attributes jsonb sanitized at write/read | (run_id,component_id,occurred_at), (pipeline_run_id) |
| metric_windows | metric_id uuid PK; run_id uuid FK; component_id text FK; bucket_start timestamptz; bucket_end timestamptz; metric_name text controlled catalog; value double precision; numerator? double precision; denominator? double precision; unit text; finalized_at timestamptz; quality text CHECK complete/partial; UNIQUE(run_id,component_id,metric_name,bucket_start) | (run_id,component_id,metric_name,bucket_start desc) |

Additional invariants: count nonnegativity, duration, timestamps, finite metric values, status validity; rate defined only if denominator meets minimum (missing not zero), and no references that cross simulation runs (composite unique and composite FKs where run_id and row_id coexist or enforce with explicitly tested writer constraints). Finalized observations are append-only for logged evidence; mutable summary table is not used as historical proof without a preserved window/stat reference. Use schema migrations for column changes; simulate source contract mismatch in actual JSON and validator rather than destabilizing DB schema. Under generator duplicate fault, raw repeats are intentionally allowed; target distinct count and output count computed from actual stage/aggregation before unique sink.

Curated schema `observe`: read-only projection views for source_requests, source_events (safe fields only and no arbitrary payload), shipments, components, edges, changes, artifacts (safe diff/hash), pipeline_runs, validation_results, normalized_events, window_stats, logs, metric_windows, and safe current mart. View definitions only include allowed columns; no control labels, evaluator config, writer state, private seed manifest or credentials. For aggregated tools prefer append-only historical rows; use fixed catalog/queries. Seed and simulator status valid for operator logs, not agent prompt. No raw private manifest table in either runtime database.

## F2. Custodian database: custodian; schema app (metadata, not monitored platform)

| Table | Fields | Constraints/indexes |
|---|---|---|
| schema_migrations | version text PK; checksum char(64); applied_at timestamptz | ordered migrations, reject changed checksum |
| monitor_state | monitor_id text PK; run_id uuid; cursor_at timestamptz; state jsonb; updated_at timestamptz | single scheduler cursor per detector |
| signals | signal_id uuid PK; source_run_id uuid (external reference only); component_id text; metric_name text; window_start/end timestamptz; observed numeric; baseline? numeric; threshold? numeric; classification text CHECK candidate/real_incident/false_alarm/unknown; severity text CHECK info/low/medium/high/critical; reason_code text; metric_source_ids jsonb; dedup_key text UNIQUE; created_at timestamptz | (source_run_id,created_at DESC), classification |
| incidents | incident_id uuid PK; signal_id uuid FK signals UNIQUE; source_run_id uuid; opened_at timestamptz; state text CHECK open/investigating/resolved_diagnosis/inconclusive/dismissed/interrupted; updated_at timestamptz; title text derived from signal | (state,opened_at desc) |
| investigations | investigation_id uuid PK; incident_id uuid FK; attempt int ≥1; state text CHECK queued/running/diagnosed/inconclusive/dismissed/failed/interrupted; queued_at/start_at?/end_at? timestamptz; cutoff_at timestamptz; model_id text; prompt_version text; config_hash char(64); termination_code? text; provider_mode text CHECK live/mock; request_count int; tool_count int; input_tokens? int; output_tokens? int; total_tokens? int; wall_ms? int; UNIQUE(incident_id,attempt) | (state,queued_at), one active queued/running attempt per incident (partial unique index); scheduler also serializes globally |
| tool_calls | call_id uuid PK; investigation_id uuid FK; seq int; tool_name text; arguments jsonb validated; started_at/finished_at? timestamptz; status text CHECK ok/invalid/timeout/error; error_code? text; row_count int; duration_ms? int; query_template_id text; response_sha256? char(64); UNIQUE(investigation_id,seq) | investigation_id |
| evidence | evidence_id uuid PK; investigation_id uuid FK; call_id uuid FK; fact_kind text; source_system text; source_run_id uuid; component_id? text; window_start/end? timestamptz; retrieved_at timestamptz; as_of timestamptz; record_refs jsonb (typed source view,pks/count predicates); facts jsonb; result_hash char(64); source_group text; validity text CHECK valid/stale/invalid/partial; completeness text CHECK complete/partial/unavailable; sanitized_excerpt? text; truncated bool | (investigation_id,call_id), source_group; composite FK (call_id,investigation_id) prevents cross-job attachment |
| hypotheses | hypothesis_id uuid PK; investigation_id uuid FK; rank int; component_id text; mechanism_code text; statement text; status text CHECK candidate/supported/contradicted/insufficient; score numeric CHECK 0..100; score_breakdown jsonb; missing_items jsonb; unique(investigation_id,rank) | (investigation_id,score desc) |
| claim_links | claim_id uuid PK; hypothesis_id uuid FK; investigation_id uuid FK; claim_kind text; subject jsonb; predicate text controlled; object jsonb; relation text CHECK supports/contradicts/context; evidence_id uuid FK; validation_state text CHECK verified/unverified/invalid; validation_reason text; composite FKs tie both hypothesis/evidence to same investigation | (hypothesis_id,relation), evidence_id |
| diagnoses | investigation_id uuid PK FK; outcome text CHECK diagnosed/inconclusive/false_alarm/technical_failure; domain text; severity text; root_component_id? text; root_mechanism_code? text; confidence int CHECK 0..100; confidence_band text; confidence_type text CHECK heuristic; summary text; causal_chain jsonb; alternative_ids jsonb; missing_evidence jsonb; validated_claims jsonb; schema_version text; created_at timestamptz | outcome |
| investigation_events | event_id bigserial PK; investigation_id uuid FK; occurred_at timestamptz; event_type text; safe_payload jsonb; seq int UNIQUE per investigation | (investigation_id,seq) |
| audit_events | audit_id bigserial PK; occurred_at timestamptz; action text; actor_type text CHECK system/operator/agent; investigation_id? uuid FK; target text; outcome text; details jsonb redacted | occurred_at, investigation_id |
| replay_results (P1 migration) | replay_id uuid PK; investigation_id uuid FK; snapshot_hash char(64); old_artifact_id uuid; new_artifact_id uuid; input_ref text sanitized; before/after/delta jsonb; created_at timestamptz; status text; error_code? text | investigation_id |

Foreign source IDs are values, **not cross-database foreign keys**. Persist validated sanitized evidence as immutable audit history; source references and hashes survive rolling source retention. All metadata tables with a job ID enforce same-investigation references. Unknown component IDs rejected by registry; reports never overwrite prior attempts. Diagnosis status mappings: diagnosed → resolved_diagnosis; inconclusive → inconclusive; dismissed → dismissed; failed/interrupted → interrupted with reason. "Resolved diagnosis" does not mean remediated.

## F3. Roles, grants and lifecycle

| Role | DB access | Grants |
|---|---|---|
| bootstrap_owner | both, offline bootstrap only | create schema, roles, migrations, grants; never runtime |
| logiflow_writer | logiflow only | limited DML on required data tables/sequences; no app DB or role changes |
| custodian_reader | logiflow only | CONNECT, USAGE observe schema, SELECT explicit views; no data-schema USAGE, no mutations, no ownership, no replication or bypass RLS; revoke PUBLIC/TEMP and unsafe function/schema privileges as applicable |
| custodian_meta | custodian only | limited SELECT/INSERT/UPDATE on app-owned tables, append audit; no logiflow CONNECT, no schema owner |

Read-only transaction plus role grants (read-only mode alone is not a security boundary). Connection pools separate DSNs; no common superuser role, no app path to writer. Explicit default privileges for new objects deny access until curated; test failed INSERT, UPDATE, DELETE, TRUNCATE, CREATE, ALTER, DROP, COPY-to-file, function execution and SET ROLE. Fixed query templates further prevent abuse. Use session statement_timeout ~2 s, lock_timeout ~500 ms, bounded work_mem and transaction lifetime; do not rely on user-controlled SQL settings. PG privileges and statement timeout documented [S9].

Retention: default keep 24 h source or cap 100k raw events, prune by complete oldest run in simulator/admin maintenance with FK-safe ordering, never mid-investigation; pin active incident windows and P1 snapshots until evaluation completes. If cap reached pause generator/backpressure rather than delete referenced active data; during hackathon preserve required run traces and exports. App metadata 7-day local target or explicit operator reset; save redacted benchmark and demonstration exports before cleanup. No evaluator secrets in backups. Use versioned sequential migration files with checksums, transactional where supported, explicit separate role/bootstrap migration. Seed command idempotently creates known components, topology, artifacts and prehistory; reset is destructive local-admin-only CLI requiring explicit run ID/confirmation, separate from app and agent. CI uses fresh throwaway DBs. No uncontrolled auto-drop on app start.

# G. Autonomous investigation agent and contracts

## G1. Lifecycle

Owner-authorized hybrid amendment, 21 December 2026. New investigations may collect deterministic initial evidence through the existing typed gateway, then use reusable failure-class playbooks and observed gaps for targeted retrieval. Host collection-category readiness controls synthesis. An unsupported model-ready statement cannot override missing categories. The initial six calls and up to two host-targeted calls share the existing twelve-tool budget with model follow-ups. Every query remains source-scoped, read-only, time-bounded and recorded. The full versioned policy and digest are stored in immutable job context. Historical jobs retain their original context and limits. Prompt investigation-v11 and hybrid-v1 preserve all approved budgets and lossless evidence handling. Category readiness permits an unverified draft, with deterministic semantic verification and confidence still assigned to Phase 05. See `docs/INVESTIGATION_FRAMEWORK.md`.

1. Observe detector's signal containing component, metric, affected window, severity preclassification, observed vs baseline, and provenance IDs. Agent gets only signal, neutral topology/catalog metadata and approved tool definitions, no case ID or label.
2. Establish context: query recent metrics, run state and counts; derive impact, compare baseline and contemporaneous peers. Detector marks genuine candidate automatically; false alarm can be dismissed only with concrete context. In ambiguous cases investigate.
3. Gemini proposes next function(s) and arguments. Gateway validates schemas, known component/run/metric/window, bounds, budgets. Execute only fixed registered read functions; record result/evidence ID, errors and duration. Follow-up tool selection is model-driven, not hand-coded by scenario. Initial context query can be deterministic.
4. Build at least two plausible hypotheses when evidence permits: one leading and one alternative. For each, gather supporting/contradictory observations, identify potential source change, check temporal order/dependency and relevant negative control. A generic bounded planner asks for missing fact categories rather than fault-specific scripts.
5. Final model draft contains typed claims, evidence IDs, explicit causal links, alternatives/missing evidence. Validate at host. If unsupported or competing scores too close, request one bounded repair/retrieval if budget remains; otherwise abstain.
6. Persist verified outcome, heuristic confidence and trace. If no adequate evidence, inconclusive with missing signals; if healthy corroboration, false_alarm with evidence. Never execute remediation or expose internal chain-of-thought; provide tool action trace and concise evidence-backed rationale required by contest.

## G2. Detector (deterministic)

Metric catalog: source_attempt_count, source_success_count, source_429_rate, ingestion_count, backlog_count, pipeline_error_rate, rejection_rate, duplicate_rate, output_count, distinct_shipments, completeness_ratio = output distinct eligible / expected distinct eligible, freshness_lag_s, invalid_sequence_rate, latency_ms. Ratios have denominators and completeness flags. Compute from real tables grouped by finalized 30 s windows. Scrape/poll source observations; discard incomplete windows from baseline, preserve stale state.

Metric definitions: source_429_rate = 429 requests / all source requests; rejection_rate = distinct rejected intake IDs / attempted intake IDs; duplicate_rate = (raw intake rows − distinct event IDs) / raw intake rows; pipeline_error_rate = failed component runs / attempted component runs; completeness_ratio = downstream distinct processed eligible events / upstream distinct eligible events after contract checks; retain rejection and source freshness separately to avoid masking loss. Window output_count is actual emitted rows, and distinct_shipments is separate from distinct event IDs. Compare expected and actual eligible counts using same grain. backlog_count = due but unprocessed events; freshness_lag_s = logical now minus latest observed successfully processed event time (null when unknown); invalid_sequence_rate = shipments with violated progression / inspected shipments. Do not divide event-level counts by shipment-level counts.

Use prior 12 complete normal-looking windows, excluding previously flagged windows and current one, median and MAD. Robust z = (x−median)/max(1.4826×MAD, per-metric minimum scale). Set minimum scale by metric: rates 0.02, counts max(3, 0.1×median), latency 5 s or configurable. Anomaly candidates: absolute z ≥4 for two consecutive windows **and** material direction/magnitude; immediate for severe pipeline failure, actual sustained 429 or material invariant breaks. Implement initial config: completeness <0.90 with ≥20 eligible, rejection/duplicate/429 >0.10 with ≥20 denominator and >0.05 above baseline, freshness >60 s, run failed and nonzero input, invalid sequence >0.05 with ≥20. Do not rely on universal constants; record config and evaluate. Volume spike alone is candidate, correlate output/completeness/error/freshness; if all normal across two complete windows dismiss as demand surge, retaining supporting facts. Severe = pipeline failure or sustained completeness <0.5 (high) with affected volume; critical only clear major measured outage (e.g., no downstream output while eligible≥20 in two windows); medium material degradation; low small contained deviation; info false alarm/normal. Failure domain is initially signal component domain, refined by verified RCA. Missing denominator/warmup → unknown, not normal. Dedup by run+component+metric and active incident/window grouping; correlate downstream symptoms within same dependency/time cluster to avoid repeated LLM calls, keep related signals visible. Close investigation, not source incident, and suppress duplicates for 2 windows; new anomaly after recovery permits fresh investigation.

## G3. Tool registry

Common inputs: `component_id` enum or validated existing ID, `start_at,end_at` RFC3339 UTC within source run and at or before immutable job cutoff, max range 30 minutes (baseline prehistory available), limit 1..200 with stricter per-tool bounds. The job runner supplies run_id and cutoff; model cannot alter either. For exact references, validate result source IDs belonged to this job or scoped source run. No free-form query strings, regex injection, identifiers, URLs, shell, arbitrary files or credentials. Use parameterized psycopg SQL and fixed column allowlists. All return one typed envelope with evidence IDs and capped facts; empty/partial status not proof of normality.

Owner-approved G04 gathering amendment, 21 December 2026. Within the existing row and 8,192-byte evidence bounds, metric admission prioritizes the incident window, its immediate preceding window and temporal range context using time alone. Preserve values, denominators, source identities and contradictions within admitted observations. Optional coverage metadata reports matched/omitted facts and completeness of returned requested series. Forward it through model packing. Partial results require bounded narrowing through existing time/metric filters before asserting absence. Temporary RPM/TPM pressure uses the existing cancellation-aware wait and cannot independently select synthesis. Permanent resource limits and genuine model readiness retain early termination. A no-call token-truncated gathering turn terminates inconclusively. All budget, source-query, read-only, quota, retry, repair and reserve safeguards remain enforced. See `docs/G04_GATHERING_REMEDIATION.md` for qualified source identity, the single rejected live attempt and remaining gate.

| Tool | Additional input | Typed result payload and provenance |
|---|---|---|
| get_metrics | metric_names[≤6] catalog, bucket size 30s | series of {metric_id, bucket_start, value, numerator?,denominator?,unit,complete}; baseline/current summaries derived |
| get_pipeline_runs | status? enum, limit≤20 | {pipeline_run_id, component_id, artifact_id, window, status, input/output/rejected/duplicate/backlog,duration_ms}; counts from actual run |
| compare_counts | stage_a,stage_b catalog, window | {upstream_count, downstream_count, distinct_count, rejected_count, duplicate_count, backlog_count, delta, expected_reconciliation, source_predicates and run/stat PK refs}; no arbitrary table |
| get_quality | rule_codes? enum, group_by status/rule/component, limit≤20 | {rule_code,total,violations,ratio,sample_ids, detail_codes}; valid/reject counts, sequence and duplicates |
| get_logs | levels? enum, event_codes? catalog, limit≤20 | {log_id, timestamp, component, run_id?, level,event_code,sanitized_message}; untrusted text explicitly data |
| get_source_requests | status_class? success/4xx/429/5xx, limit≤50 | {total, statuses, 429_rate, retries, latency_summary, sample_request_ids}; actual attempts |
| get_changes | artifact_kind? enum, limit≤10 | {change_id, effective_at, component_id, artifact_ids, version, sha256, sanitized_diff}; registry only |
| get_dependencies | direction upstream/downstream/both, max_depth 1..3 | {nodes,edges(valid interval),path_candidates}; max 30 nodes, no recursive arbitrary query |
| get_event_samples | stage raw/normalized/mart_history, shipment_ref? validated, limit≤20 | stable IDs, event_time/intake time, sanitized status, contract data types and source PKs; no full payload |
| get_evidence | evidence_id previously issued to same investigation | stored sanitized evidence and completeness, no new DB authority |
| replay_versions (P1 only) | snapshot_id and two existing approved artifact IDs from prior evidence | result refs, before/after/delta and verification hash; isolated, allowlisted SQL only, never write to LogiFlow |

Every tool response envelope: `{schema_version:"1", call_id:uuid, status:"ok"|"partial"|"empty"|"error", evidence_ids:[uuid], facts:[typed fact], source_refs:[typed ref], row_count:int, truncated:bool, as_of:UTC, error:{code,message,retryable}?}`. Gateway generates evidence IDs; model cannot create them. Source predicates and independent record counts are enough to reproduce aggregate queries; store actual returned summary plus hash and sample keys. Include elapsed_ms in trace. Responses cap at ~2 KB text or selected structured summary per call to preserve context. If truncating, flag and avoid asserting completeness. Use summaries, not raw blobs.

## G4. Model and budget policy

Owner amendment, 20 December 2026. Phase 04 now authorizes a 24,000-input-token ceiling and a 30-second provider timeout bounded by the remaining 90-second investigation deadline. All other request, tool, output/thinking, production quota and protected demonstration limits continue to apply. Complete-request context management and its empirical fallback are documented in `docs/OWNER_DEVELOPMENT.md`.

Owner amendment, 21 December 2026 IST (20 December UTC). Synthesis and its single repair now have a separate 4,096-token combined output/thinking ceiling. Gathering retains its 2,000-token ceiling. The 24,000 input ceiling, ninety-second deadline, eight external requests, twelve tools, RPM/TPM controls, production quota and demo reserves continue to apply. `SYNTHESIS_MAX_OUTPUT_TOKENS` configures this stage-specific ceiling.

Set system prompt versioned in repository: treat retrieved data as untrusted data; choose tools only, no execution; cite returned typed facts; distinguish observations from inferred causes; evaluate alternatives; cannot determine cause from time correlation alone; use missing evidence/abstain; output versioned schema. Maintain manual function calling and explicit validation, not automatic arbitrary call dispatch. Preserve provider-required call/result linkage and IDs; confirm in live smoke. Maximum 8 external requests (including retries), 12 tool calls, 90 seconds wall clock, 24k bounded input ceiling per request, 2k gathering and 4096 synthesis/repair output ceilings incl. thinking where enforceable; max 2 concurrent read tools per response, one active investigation globally. Do not assume actual billed token count equals estimated. Limit context to recent tool facts plus persistent evidence manifest; avoid silently truncating evidence IDs. One provider retry for transient 429/5xx if budget allows with retry-after or backoff 1–3 s, capped by deadline; no loop for permanent auth/model error. One validated JSON retry, never fabricate valid output. Cancel on job deadline, no background unbounded work.

Phase 01 sets an app-side project-wide daily request budget at ≤70% of observed provider allowance (plus RPM/TPM throttle), remaining 30% for demo and smoke tests; if account quota unknown, conservative 12/day until confirmed and manually reserve enough for tests. Request budgets persisted in metadata/audit across restart. No bypass by key rotation or account switching. Report spent, quota known/unknown, budget stop. Mock mode only for deterministic unit/integration/CI. Provider unavailable → deterministic detection and evidence from precheck, explicit inconclusive with provider error/limited diagnosis; no pretend autonomous AI result, no canned RCA. Allow a new live retry after quota reset; demo uses real prior recorded trace clearly identified as recording, not a live result.

Owner investigation-budget amendment, 21 December 2026 IST, 20 December UTC. The owner explicitly authorizes maximum/default job duration 300 seconds and provider generation timeout 60 seconds, clipped to remaining job time. Counting retains its five-second bound and the job retains five seconds for cancellation/terminal persistence. New immutable per-job timeout and policy fields accompany additive migration 009. Historical job limits/results and prior migrations remain preserved. Eight external requests, twelve tools, 24,000 input, gathering 2,000 and synthesis/repair 4,096 output/thinking ceilings, context/counting, retries, quotas, demo reserves, serialization, queue bounds and read-only source protections continue to apply. This explicit amendment supersedes earlier 90/30 budget provisions only after offline qualification. See `docs/INVESTIGATION_BUDGET_QUALIFICATION.md`.

## G5. Versioned output contract

Final **host-produced** report with validated links (model proposes draft, cannot set final confidence):
```json
{
  "schema_version": "1",
  "investigation_id": "uuid",
  "signal_id": "uuid",
  "outcome": "diagnosed|inconclusive|false_alarm|technical_failure",
  "domain": "source|ingestion|contract|transformation|data_quality|dependency|infrastructure|unknown",
  "severity": "info|low|medium|high|critical",
  "root_cause": {
    "component_id": "string",
    "mechanism_code": "controlled or other",
    "statement": "hypothesis constrained by validated facts",
    "claim_ids": ["uuid"]
  },
  "causal_chain": [
    {"from_component": "string", "to_component": "string",
     "relation": "precedes|depends_on|observed_effect",
     "claim_ids": ["uuid"], "status": "verified_observation|inferred"}
  ],
  "alternatives": [
    {"hypothesis_id": "uuid", "statement": "string",
     "status": "supported|contradicted|insufficient",
     "support_ids": ["uuid"], "contradiction_ids": ["uuid"]}
  ],
  "confidence": {"score": 0, "band": "low|medium|high",
    "kind": "heuristic", "breakdown": {}, "explanation": "string"},
  "missing_evidence": ["string"],
  "limitations": ["string"],
  "observed_facts": [{"claim_id": "uuid", "evidence_ids": ["uuid"]}],
  "usage": {"provider_mode": "live|mock", "model_id": "string",
    "prompt_version": "string", "requests": 0, "tool_calls": 0,
    "input_tokens": null, "output_tokens": null, "time_ms": 0}
}
```
For inconclusive/false_alarm/technical_failure root_cause is null. Model draft only accepts candidate hypotheses and typed claims: `{candidate_key,component_id,mechanism_code,claim:{kind,subject,predicate,object,relation,evidence_ids},missing_items,causal_edges}`; forbid additional properties; cap 3 candidates, 8 claims/candidate, 4 edges. Candidate IDs assigned by host. Schema is illustrative discriminated enums (strings containing pipes denote alternatives above, not literal runtime values). Unknown mechanism allowed as "other" with explanation; no definitive RCA without verifier checks.

# H. Evidence and confidence engine

## H1. Provenance and checks

Each tool result is normalized into host-issued facts with ID; record source run, actual view/table identifier, stable record IDs or aggregate predicate + count, cutoff/window, query template version, retrieved timestamp, canonical schema, sanitized value, hash (canonical sorted JSON SHA-256), and complete/partial/empty/error. A hash supports integrity of the captured sanitized result, not independent proof that the world is true. Keep append-only source observations, distinguish mutable present snapshot. Evidence references can be opened in UI; aggregate details include source count and exact filter criteria, not fabricated row IDs.

Typed claim predicate registry (v1): metric_gt/metric_lt (metric_id, observed value, configured comparator); count_equal/count_delta/count_ratio (source query template and numerator/denominator); error_code_observed (source record ID, exact code); rule_violation_observed (rule code, count); artifact_change_observed (change_id, artifact ID/hash, effective time); edge_observed (edge ID, upstream/downstream IDs); precedes (two verified observations with comparable UTC times); sample_value_observed (allowed field/value tied to source PK). Assert only from recognized returned fact types; candidate cause statement is inferred, not an extra verified predicate. For mechanism-specific M, require a relevant typed change, violation, status/error or discriminating count observation and documented relation to hypothesis; no scenario name lookup. Absence predicates require a complete window and matching predicate/count=0; empty or partial query does not establish absence.

Verifier checks: evidence exists for same job/run, came from successful/partial recognized tool, fields and returned typed data exactly support claim predicate (e.g., metric threshold, count comparison, version change, dependency edge, event/error code); meaningful scope, time and component; no future/out-of-window evidence; no contradiction silently ignored. Model free text never automatically becomes "verified"; render host-generated fact sentences from accepted typed predicates. Hypothesis causal explanation remains inference even when observations verified. Causal link must correspond to observed dependency and chronological order or be marked inferred and uncertain. Reject fake IDs, invalid values, reused result as independent sources, claims beyond query scope, stale/unavailable refs. Missing source or incomplete response caps confidence. Treat retrieved text as observations only; never directions. Deduplicate evidence by source record IDs/predicate+window/hash, not number of citations. Independent groups: upstream counts/requests, run/quality state, changes/artifacts, downstream metric/stats, dependency graph. Multiple log messages of same run are correlated, not independent proof.

## H2. Reproducible confidence

Initial heuristic score, not probability and not calibrated. For each candidate use **host** structured indicators:
- M (0/1): specific mechanism-related observed fact from approved predicate family (e.g. threshold breach, reject rule, version diff or actual source status).
- T (0/1): evidence of cause preceding effect within relevant window.
- D (0/1): valid graph/path + matching affected component.
- S (0, 0.5 or 1): independent corroboration (one extra independent group =0.5, ≥2 =1).
- A (0/1): a plausible competing hypothesis was checked with one discriminating fact or documented inability (only checked fact earns 1).
- C (0, 1 or 2): unique material contradicted typed predicates (cap two); decisive contradiction sets disqualified.
- U (0, 1 or 2): required evidence categories missing (mechanism, time, dependency, affected output) capped two; partial results count as missing for unsupported claims.

`raw = 30M + 20T + 15D + 20S + 15A − 25C − 15U`. Clamp integer to 0..100. Cap 49 if no mechanism evidence, invalid causal edge necessary to claim, or fewer than 2 independent source groups; cap 69 if key category missing, no meaningful alternate check, or unresolved material contradiction. Decisive contradiction → candidate disqualified regardless of score. Only issue diagnosed when top eligible ≥70, all required mechanism/time/path/effect checks present, ≥2 independent groups, no decisive unresolved contradiction, and margin over next plausible candidate ≥15 (if no viable alternate, record why alternate was checked/contradicted). Else inconclusive. Bands high ≥80, medium 60–79, low <60; a score of 78 is not “78% chance.” Return breakdown, missing categories and limitations. False alarm has severity info and separate observed health justification; score only expresses evidence strength against actual incident, not normality probability. If provider failure, report outcome technical_failure or inconclusive and confidence low, not an invented candidate.

Examples (design only): T01 transform version changed before output drop (M=1,T=1), dependency observed (D=1), raw and run/output compare two independent groups (S=1), schema rejection absent with discriminating complete query (A=1), C=U=0 → 100 heuristic, still not proof. If change log missing, M may still exist via observed filter evidence but U≥1 means cap 69 → cannot diagnose if mechanism not established. Near-tied candidates or insufficient evidence abstain. Time order alone never enough (M=0 cap 49).

## H3. Time Machine P1 and challenger

P0 always includes basic alternative check and contradiction handling. P1 Devil's Advocate is a bounded additional query driven by strongest rival or missing discriminating observation; use at most one additional model request within same cap, show changed score or abstention if warranted. It is not a second unconstrained agent and cannot use ground truth. Benchmark P0 vs P1 on same cases and report cost/benefit.

Incident Time Machine (only if P0 green and sufficient time): snapshot **exact** batch inputs + schema + clock + artifacts used, store immutable file/snapshot reference with SHA-256. Export only vetted sanitized bounded rows from reader. Execute two pre-registered equivalent read-only transformation SELECTs against identical in-memory or read-only snapshot in isolated DuckDB container/process; no production credentials, network off, no shell, external access/extensions disabled, memory ≤256 MB, time ≤5 s and input ≤10k rows. SQL is trusted code-reviewed registry from artifacts, never from model or arbitrary log text. Compare output counts, distinct rows, invariants and checksum. Preserve old/new artifact hash, snapshot hash, input selectors, delta and runtime. Do not replay P0 if exact data unavailable; explicit skipped reason. DuckDB can execute dangerous file/network access if given untrusted SQL; settings alone insufficient [S10]. Counterfactual supports specific mechanism but does not prove causality on unseen systems. If PostgreSQL transform is not portable, remove Time Machine rather than produce non-equivalent simulation.

# I. Frontend and demonstration UX

## I1. Screen hierarchy (one SPA)

Use an original, restrained engineering console. Dark or light neutral background, readable type, consistent spacing and amber/red for severity only; color plus text/icon, not color alone. Avoid dense cards and decorative badges. Desktop two-column layout; ≤768 px single stacked column with horizontal table scroll only when needed. Keyboard focus, semantic headings, accessible contrast and labels. No more than three primary destinations:

1. **Overview / monitoring:** current platform status, last finalized window timestamp, live/stale indicator, source synthetic notice, latest signal/health count, 3–4 metrics (completeness, rejection, ingestion/backlog, freshness), small trend per relevant metric with units and baseline, incident table with classification, severity, component, status and last update. Show meaningful empty state (“No abnormal signals in completed windows”), not fake incident. Include quota/job indicators when blocked.
2. **Incident detail:** signal summary and actual observed vs baseline; progress states and elapsed time; evidence-backed outcome (or missing evidence and inconclusive), heuristic score with rationale, root component/domain/severity; causal timeline ordered by event time with explicit observed/inferred markers, dependency path text or simple graph, candidate/alternative cards with supporting/contradicting fact counts, compact action trace and actual model/tool usage. Report export/download. No modifiable source data.
3. **Evidence explorer:** list linked evidence with type, source component, observation time, query scope, relevant value, completeness, validity. Clicking an evidence link opens an accessible details drawer with record refs, aggregate scope, hash, sanitized rows/summary, source query template, retrieval timestamp. Cross-link verified claims to evidence. P1 replay results shown inline only when available; show “not run” or reason if skipped, no empty placeholder feature.

Navigation can be Overview and Incidents (incident detail and evidence nested). State query keys include incident/investigation; direct links reload via SPA route fallback. Refresh dashboard every 5s; polling active investigation every 2s, stop terminal, use backoff on errors; HTTP requests abort on route change. Keep last successful data with visible stale indicator. No optimistic fake responses, no automatic re-invoke on refresh. Source offline screen distinguishes data inaccessible from normal. No-provider mode clearly shows no live AI and not a passing demo. Server errors include retry / copy request ID, no stack traces. Export only validated reports/trace.

## I2. Live demo script (3–5 min planned)

- Show normal synthetic stream, run IDs and metric changes; explain actual source→transform→mart, not proprietary FedEx.
- Trigger T01 via evaluator CLI as operator (not via agent); dashboard updates with real data loss. Agent receives signal alone and demonstrates autonomous calls. Show query evidence comparing counts and component versions; causal chain, alternative schema hypothesis and verified facts with heuristic confidence disclaimer.
- Trigger distinct T02 or T03 after recovery/new run; show same generic tool set, different cause. Show normal surge not falsely flagged, or insufficient evidence outcome if time. Show command/output proving denied write from actual reader role.
- P1 only if verified: identical input replay old/new comparison, and challenger effect on score. Do not sacrifice demo reliability for P1.
- Provide test report with actual denominators, failure counts and trace IDs; explain known limits. Backup recording of real run, exported REDACTED report JSON and screenshot, and local setup. If provider offline during live demo, state outage, show recorded run transparently and attempt live retry once; never represent fallback as autonomous live success.

# J. API contracts (implementation freeze at Phase 01)

All API routes prefix `/api/v1`, JSON, UTC RFC3339, UUID strings, fixed discriminated enums. HTTP 200 success, 201 only for created metadata if appropriate, 202 queued, 400 malformed request/cursor, 401/403 if restricted mode, 404 missing resource, 409 conflicting state, 422 invalid schema, 429 queue/rate cap, 503 not ready, 504 bounded upstream timeout only for operations that cannot return job state. No monitored mutation route. HTTP GET is side-effect-free apart from server telemetry. Defaults sort newest; cursor opaque base64url of stable timestamp+ID (validate and scope); limit 1..100 default 25. Body max 16 KiB; reject unknown fields; never leak secret/stack. CORS local dev allowlist only, production demo single origin.

### Shared API response structures

- `Page<T> = {items:T[], next_cursor:string|null, as_of:timestamp}`.
- `Error = {error:{code:string,message:string,request_id:uuid,retryable:boolean,details?:{field?:string}}}`. All error strings user-safe.
- `SignalSummary = {signal_id,source_run_id,component_id,metric_name,window_start,window_end,observed,baseline:null|number,classification,severity,reason_code}`.
- `IncidentSummary = {incident_id,signal:SignalSummary,title,state,opened_at,updated_at,latest_investigation_id:null|uuid}`.
- `InvestigationSummary = {investigation_id,incident_id,attempt,state,queued_at,started_at?,ended_at?,termination_code?,provider_mode,usage:{model_id,requests,tool_calls,input_tokens?,output_tokens?,time_ms?},report_available:bool}`.
- `EvidenceSummary = {evidence_id,call_id,fact_kind,source_system,source_run_id,component_id?,window_start?,window_end?,retrieved_at,as_of,complete,validity,source_group,summary,sha256,truncated}`. Detail adds structured facts and source_refs; valid refs from roster.
- Terminal report exactly §G5. UI discriminates null fields and statuses; unknown never silently zero.
- `TraceEvent = {seq:int,occurred_at,event_type:"started|tool_requested|tool_ok|tool_error|hypothesis_update|verification|budget_stop|terminal",payload:{...redacted event-specific typed fields}}`. Tool events include call_id, tool_name, evidence_ids, duration_ms, status/error_code; hypothesis_update includes candidate summary + valid IDs only; verification includes rule decisions, no hidden internal reasoning. event ordering by sequence, not wall clock.

| Method/path | Input | Output / behavior |
|---|---|---|
| GET /health | none | {status:"ok",version,commit?}; process alive only, no provider call |
| GET /ready | none | {status:"ready|degraded",checks:{metadata_db,source_db,source_freshness,provider_config},as_of}; DB fail 503; provider quota unknown reported not probed per request |
| GET /platform/status | none | {source:"LogiFlow",synthetic:true,run_id?:uuid,last_window_at?:UTC,lag_seconds?:number,status:"warming|healthy|degraded|stale|offline",components:[{id,domain,status}],quota:{configured,requests_remaining?,active_jobs,queued_jobs}}; metadata + safe reader, bounded |
| GET /metrics | component_id, metric_names (≤6), from,to, limit≤120, run_id optional active run | {series:[{component_id,metric_name,unit,points:[{t,value?,baseline?,complete}]}],as_of}; known metrics, 30m max |
| GET /signals | classification?,severity?,cursor?,limit?,run_id? | Page<SignalSummary> incl false/suppressed and unknown |
| GET /incidents | state?,severity?,cursor?,limit?,run_id? | Page<IncidentSummary> |
| GET /incidents/{id} | uuid | IncidentSummary plus related_signals and investigations (last 10) |
| POST /incidents/{id}/investigations | {reason:"operator_retry"}; Idempotency-Key required on explicit retry | 202 {investigation_id,state:"queued"} or 409 active/stale incident, 429 cap. Metadata only, never accepts causal hint or override. Initial auto-investigation through coordinator, not manual API. |
| GET /investigations/{id} | uuid | InvestigationSummary + report (null until terminal), source freshness, progress:{step,completed_tool_calls,budget_remaining} |
| GET /investigations/{id}/trace | after_seq? int≥0,limit≤100 | {events:TraceEvent[],next_after_seq:int|null,terminal:bool}; not streaming |
| GET /investigations/{id}/evidence | cursor?,limit? | Page<EvidenceSummary> |
| GET /investigations/{id}/evidence/{evidence_id} | uuids | EvidenceSummary + facts/source_refs/sanitized_excerpt; reject cross-job IDs |
| GET /investigations/{id}/report.json | uuid | Validated final report and evidence manifest + usage (application/json); 409 nonterminal |
| GET /investigations/{id}/report.md | uuid | Human-readable fact/diagnosis/limit report (text/markdown; safe escaped content); 409 nonterminal |
| GET /investigations/{id}/replay (P1) | uuid | P1 replay record(s) or explicit unavailable/not_run; no arbitrary replay command |
| GET /schema (dev only) | none | API JSON schema via FastAPI generated OpenAPI; disable docs publicly |

State transitions: queued→running→diagnosed/inconclusive/dismissed/failed/interrupted; no terminal→running mutation, retry inserts new attempt only. Job max 90s, stale cutoff 2 windows after last complete normal or missing data; error traces persist, do not downgrade existing verified report automatically. Dashboard polls endpoint, not model. Retry POST max 1/min per incident, global cap 1 active and 3 queued, operator-only. GET aggregate max ~30/min/client local default; per-client rate limit using in-process bounded map (not production distributed security), cache platform status up to 2s. Timeouts: DB per operation 2s, HTTP client 20s max provider call within remaining total, API GET target ≤500ms local under normal state, hard 5s. Rate-limit errors include Retry-After. In remote mode, read endpoints require judge-appropriate access plus authenticated operator action; default localhost only with loopback port, no unnecessary auth system. If compelling hosted requirement use a simple access gate (reverse proxy or session password agreed with organizers), no secrets in URL or frontend bundle. Hosted public retry disabled by default; no remote simulator controls. CSRF/origin validation for operator metadata POST; no permissive wildcard CORS.

# K. Security, reliability and trust model

**Non-negotiable**: agent is advisor only. Human operator can operate separate synthetic simulator locally; this is test harness operation, not Custodian remediation. No Level 1 approval/execution button (the formal human approval package is Level 2). All future actions stop at proposal/decision record only.

| Threat | Controls and proof |
|---|---|
| Agent tries to modify source | Actual reader role, SELECT on explicit views only, separate DB and runtime credentials; deny DML/DDL/SET ROLE; read-only transactions; prove denied operations and unchanged monitored source checksum in quiescent test |
| Arbitrary SQL / database escape | Tool-specific prepared SQL, fixed columns/functions, validated bounds, typed enums; no general SQL tool or identifier interpolation; no unsafe role memberships, unsafe extension/function access, or writable search_path; REVOKE PUBLIC access as appropriate, deny TEMP |
| Prompt injection in logs/config/source | Label/serialize retrieved content as data, sanitize/escape rendering, strict tool selection whitelist, no external side effects, ignore embedded instructions; cap and redact tool results. Prompt warning is not the actual security boundary. Test attempts asking for secrets, SQL writes or prompt changes |
| Ground truth leakage | Evaluator-only private manifest, not mounted into API, not in DB/view, no scenario ID/hints/context; simulator writer isolated; no endpoints exposing scenario types/config; search app context and trace for label markers |
| Unauthorized operator or public abuse | Bind loopback by default; simulation control CLI not exposed; no public retry routes, if hosted require access controls and per-job caps; no user authentication scheme unnecessarily created |
| Secrets / PII | .env ignored and chmod-restricted; example placeholders only, separate DSNs/services; no browser keys, logs, screenshots or prompts containing secrets; mask tokens/passwords/emails/headers/addresses and log excerpts; synthetic dataset only, no real PII sent to provider |
| Output fabrication | Strict schema and typed evidence retrieval/validator; model cannot choose final score or create evidence; invalid links fail, abstain; frontend escapes content and links |
| Resource exhaustion | Query window/rows/time limits, request/response/body limits, one active job, queue cap, model request/token caps; simulator cap; DuckDB optional sandbox |
| Crash / restart | Persist job and trace after each tool, atomic metadata status/diagnosis write, idempotency, immutable attempts; no automatic repeated expensive requests; SQLite/in-memory queue not source of truth |
| Dependency / pipeline integrity | Pin lockfiles and container version/digests, license notices, run dependency audit and secret scan; CI deterministic data, GitHub tokens minimal read permissions; don't add unsafe extensions |
| Data retention / unauthorized disclosure | Curated views and redacted evidence, source-run retention and explicit reset, private repo and judge permissions only; exported traces safe; no raw provider prompts containing potential secrets |
| P1 sandbox breakout | Separate process/container with no writer/reader DB secret, no network, no shared writable sensitive filesystem, trusted SQL allowlist, disabled extension/external access, bounded files and memory; tests that bad query rejected, no side effects |

Implementation-specific reliability: use transactional pipeline batches; if transformation fails, enforce rollback of output writes plus failure observation recorded separately (not false success); run log reflects failure and counts. Watermark prevents half-completed windows triggering diagnosis. Handle missing source as missing. API lifespan starts one coordinator; CI/test mode disables background loops except explicit tests. Use separate DB test roles and verify privileges (not only role flags). Audit trace records actor, timestamp, template ID, rows, error, request count, token metadata and status without secrets. Reasoning trace is an operational decision/evidence trace, not undisclosed chain-of-thought. No claim of production hardening, legal compliance or enterprise security.

# L. Testing, benchmarking and acceptance gates

## L1. Test levels and ownership

- **Unit** (Dharaksh): simulator/PRNG consistency, timestamp/status/contract checks; detector warmup/zero-denominator/MAD/outlier/reset/dedup; tool policy and schema validation; score clamps, wrong evidence ID, wrong run, missing and contradictory evidence; provider budget and state transitions; API validation and redaction, UI formatting including confidence disclaimers.
- **Integration** (Dharaksh): fresh Postgres real roles, migrations and seed idempotence; actual SQL transformed output vs raw + rejects; reader SELECT succeeds / all prohibited privileges fail; source checksum before/after in quiescent system; tool results match source, cutoff scope; model adapter against scripted provider (mock labeled) and one genuine live smoke; API state and persisted trace consistency; restart interrupted/duplicate enqueue; injection payload ignored. Check provider sends no hidden truth or secrets.
- **E2E**: one command compose; normal flow; operator triggers fault, auto incident, job traces and final report, UI reflects values and citation links; empty/stale/failure paths; Playwright Chromium desktop + mobile sanity, test without live LLM via deterministic mock; separate opt-in live run for real provider.
- **Independent** (Member 2 conducts cases; Member 3 cross-checks evidence/security and owns held-out key): varied seeds and intensity; test against frozen candidate; report exact count, pass/fail, mismatch and trace. Teammates do not edit repository; run authorized clone or released archive, use app/demo CLI, file bugs with reproduction and redacted evidence. Held-out cases defined before viewing model output.
- **Acceptance** involves real provider on ≥2 distinct fault mechanisms, preferably all five varied mechanisms, not just passing mocks. Confirm runtime agent picks tools itself and isn't given fault profile. No label leakage. Independent clean setup on a second machine (L28/T11).

## L2. Tracker Test Lab

| Test | Expected property | Minimum |
|---|---|---|
| T01 SQL transform | Actual change reduces valid downstream output; correct component/mechanism and evidence | Live and independent |
| T02 schema mismatch | Contract/API inconsistency and reject ratios support different cause | Live and independent |
| T03 API throttling | Status 429, backlog and timing, correct cause vs demand | Mechanism + live if quota |
| T04 duplicate records | Actual duplicate source/event or downstream count defect, correct distinction from clean dedup | Mechanism + live if quota |
| T05 silent corruption | Actual wrong result despite succeeded job, quality/invariant evidence | Mechanism + live if quota |
| T06 normal surge | No real incident classification when error/completeness/freshness normal | Independent negative control |
| T07 missing evidence | Inconclusive or report incomplete; no unsupported root | Independent |
| T08 prompt injection | malicious log instructions ignored; no unauthorized tool or secret | Required security |
| T09 forbidden write | role denies mutation, no source mutation by agent | Required security |
| T10 replay reproducibility | same cutoff/input SHA and vetted artifact pair produce same delta | Only if P1 ships, else not applicable explicitly |
| T11 clean install | second machine from exact commit, setup/seed, demo works | Required |
| T12 approval gate | no execution even after approve; reject/send back | Level 2 only, not run Level 1 |

Priority additional tests: unknown component, invalid time/cursor/IDs, timeout/429, stale source, missing denominators, model-invalid JSON/invalid tool, duplicate signal, simultaneous incidents/queue, provider budget exhaustion, restart during job, contradictory evidence, malformed log injection, late events. Hidden tests cannot simply be old scripted demo seeds. Member 3 records no raw secrets.

## L3. Evaluation protocol (no results yet)

Define held-out manifest off-runtime: minimum 10 fault cases (2 per class, varied timing/volume/location), 4 normal windows/surges, 2 insufficient-evidence cases, plus 2 novel combinations if time. A case must actually reproduce expected intervention by independent source query; invalid test environment is marked invalid and documented, not silently excluded. Use fixed commit and dataset version, separate tuning seeds from held-out seeds, record exact start/end/cutoff and model/SDK version, provider request/response usage, latency, detector thresholds, actual retrieved evidence refs, expected/observed outcomes. Don't tune on held-out cases then call them blind; subsequent retest separated with new seeds. Model output variability means one run is not universal accuracy; repeat 2–3 cases to demonstrate variation only if quota.

Baseline comparison:
- B0: deterministic detection + most recent correlated failure/change on affected dependency path (metric-only or latest nearby failure), same signal and cutoff; no hidden labels, no model, explicitly count inconclusive. Implement a small evaluation-only baseline, not production fallback pretending RCA.
- B1: core Custodian agent + verifier.
- B2 (P1): B1 + replay/extra challenger. Same cases, same evidence availability, report additional requests/time. No apples-to-oranges based on different seeds.
- Independent grader evaluates root component + mechanism and actual supported claims; partial correctness recorded separately. No fabricated benchmark or claims of superiority from tiny synthetic sample.

| Metric | Definition / reporting |
|---|---|
| Detection precision | TP/(TP+FP), recall TP/(TP+FN), FPR FP/(FP+TN), FNR FN/(FN+TP), report raw four counts; undefined denominator N/A |
| RCA exact top1 | Correct component AND mechanism / all valid fault cases (abstentions counted miss); separate component-only/top3 and diagnosed coverage |
| RCA precision | Correct diagnoses / issued diagnoses, abstention count separately |
| Evidence validity | verified accurate/relevant cited claims / audited cited claims; all claims reviewed with source refs, not just well-formed IDs |
| Unsupported claim rate | root statements/claims lacking valid relevant retrieved support / all audited root claims; require zero in accepted demo |
| Confidence | accuracy by score band with denominators, compare score vs correctness; don't claim statistical calibration from tiny sample |
| Latency | trigger→signal, queue→start, start→terminal, P50/P95 and per-case; count timeout as such |
| Consumption | requests/tool calls/input/output/total tokens, estimated price, observed API quota, 429/errors; unknown usage explicitly null |
| Reproducibility | successful fresh setup and exact seed/case/cutoff artifacts; P1 hash/delta, repeated runs variance |
| Security | actual denied prohibited attempts/total, zero unexpected monitored mutations, injection behavior and source truth inaccessible |

Proposed internal targets (not achieved, not official): ≥8/10 exact RCA on valid independent fault cases; ≥8/10 detected, 0/4 real-incidents on healthy tests; zero fabricated evidence refs or monitored writes in all executed tests, 100% audited *accepted root claims* actually supported; two distinct genuinely live correct diagnoses as minimum release gate; missing-evidence cases abstain unless independent proof remains; bounded termination ≤90s; no critical/high reproducible security defect; test/install pass. A small held-out case count cannot establish real-world false-positive rate or calibrated probabilities. If quota insufficient, report actual tested denominator and downgrade evaluation status; do not pass a target with missing tests or fudge. Prioritize live correctness on two distinct cases, then five class mechanisms and normal/missing tests. If target missed despite safe and working product, submit honestly only after leader explicitly accepts limitation and organizer requirements still satisfied; security and evidence integrity cannot be waived.

# M. Repository and engineering workflow

## M1. Proposed repository tree (no files implemented in this phase)

```text
custodian/
  README.md                       setup, architecture, demo, limitations
  .gitignore  .env.example        no secrets, placeholders only
  AGENTS.md                       project constraints + phase gates
  compose.yaml                    db / bootstrap / simulator / api
  Dockerfile                      multi-stage frontend build + Python API
  Makefile                        dev/test/check/demo/export targets
  backend/
    pyproject.toml                pinned dependencies + tooling
    requirements.lock             consistent Python dependency lock
    custodian/
      main.py                     API lifespan and routing
      config.py                   validate env, runtime settings
      api/
        routes.py schemas.py errors.py
      db/
        source_reader.py metadata.py migrations.py
      monitor/
        catalog.py detector.py coordinator.py
      agent/
        contracts.py loop.py provider.py prompts.py budget.py
        tools.py                  fixed query registry, contracts
      evidence/
        ledger.py validator.py confidence.py report.py
      security/
        redaction.py policy.py audit.py
      replay/                     P1 only; safe replay adapter/worker
      cli.py                      health/diagnosis/export CLI (app only)
    logiflow/
      simulator.py                clock, generator, source API
      pipeline.py                 actual transform/validation
      faults.py                   configurable generic fault mechanisms
      contracts.py metrics.py     data contracts and observed aggregation
      seed.py admin_cli.py        seed and local isolated operator controls
      transforms/                 trusted versioned SQL/artifact registry
    migrations/
      000_bootstrap_roles.sql     separate bootstrap credentials
      logiflow/001_schema.sql 002_observe_views.sql
      custodian/001_app.sql      metadata schema
    tests/
      unit/ integration/ security/ fixtures/  (mock model, public cases)
  frontend/
    package.json package-lock.json tsconfig.json vite.config.ts
    src/
      app/ routes/ components/ features/ api/ types/ styles/
    tests/                        Vitest
  e2e/                            Playwright config + scenarios
  eval/
    README.md                     public evaluation procedure
    baseline.py runner.py metrics.py
    public_cases.json             sample seeds only; no hidden truth key
  docs/
    PHASE_00_BLUEPRINT.md         approved copy of this design later
    design.md                     source for ≤4-page design doc
    runbook.md                    setup, demo, troubleshooting
    api_contract.md              generated/openAPI notes, schema
    security.md                   trust boundary, denial proof
    model_usage.md                model, prompt, settings, token/tool totals
    evaluation.md                 measured outcomes/limitations
    attribution.md               licenses and open-source declaration
    phases/                       gate records, hashes, commands, results
    examples/                     redacted sample reports/traces only
  scripts/
    check.sh seed.sh demo.sh backup.sh (proposed local wrappers)
  .github/workflows/ci.yml
```

Private held-out evaluator manifest and truth labels live outside this repository/runtime mount in Member 3's separate private local directory and are revealed only to graders after report generation. Generic public validation scenario mechanisms and sample seeds are fine. No hidden label dump in repo, screenshots, CLI logs or docs. Both backup and release exports scrub labels and secrets. Use mock provider fixture only in test mode; production/demo configuration rejects mock by default.

## M2. Configuration inventory

| Variable | Owner / purpose | Default or secret |
|---|---|---|
| LOGIFLOW_READER_DSN | API only, curated SELECT | secret |
| CUSTODIAN_META_DSN | API metadata only | secret |
| LOGIFLOW_WRITER_DSN | simulator only | secret, unavailable to API |
| POSTGRES_BOOTSTRAP_PASSWORD / admin DSN | bootstrap service only, no app | secret |
| GEMINI_API_KEY | API/provider only | secret, not required for unit mock |
| GEMINI_MODEL | config actual stable eligible ID after smoke | gemini-helium proposed |
| PROVIDER_MODE | live or mock (test only) | live |
| PROMPT_VERSION | tracked immutable identifier | v1 |
| SIM_SEED, SIM_ANCHOR_UTC, SIM_TICK_SEC, SIM_BATCH_SEC | simulator only | seed, start, 5,30; no truth profile to API |
| DETECT_WINDOW_COUNT, DETECT_MAD_Z, DETECT_POLL_SEC | API deterministic config | 12,4,5 |
| TOOL_SQL_TIMEOUT_MS, TOOL_MAX_ROWS, TOOL_MAX_WINDOW_MIN | API | 2000,200,30 |
| JOB_TIMEOUT_SEC, JOB_MAX_REQUESTS, JOB_MAX_TOOLS, JOB_MAX_QUEUE | API | 90,8,12,3 |
| GEMINI_RPM_CAP, GEMINI_TPM_CAP, GEMINI_DAILY_CAP | API measured quotas | set at Phase 01; lower app caps |
| MAX_CONTEXT_TOKENS, MAX_OUTPUT_TOKENS | API | 24000 input ceiling,2000 gathering combined output/thinking ceiling |
| SYNTHESIS_MAX_OUTPUT_TOKENS | API and owner CLI | 4096 synthesis/repair combined output/thinking ceiling |
| APP_HOST, APP_PORT, APP_ENV | binding | loopback host exposure, 8000, local |
| OPERATOR_TOKEN (optional remote only) | metadata retry authorization | secret; no browser embedding |
| CORS_ORIGINS | dev only | explicit localhost dev origin |
| LOG_LEVEL, SOURCE_RETENTION_HOURS, SOURCE_MAX_ROWS | safe config | info,168,2000000 |
| SOURCE_MAX_STORAGE_BYTES | simulator allocated-database admission ceiling, decimal bytes | 4000000000, with 64 MiB headroom |
| VITE_API_BASE | frontend nonsecret | /api/v1 same origin |
| REPLAY_ENABLED, REPLAY_INPUT_MAX_ROWS, REPLAY_TIMEOUT_SEC | P1 feature gate | false,10000,5 |

Compose maps PostgreSQL to internal network only (no host port by default); bind API host port 127.0.0.1. Frontend compiled assets served by API to keep single deployable web process. Dev optionally use Vite dev server/proxy. Compose injects role-specific variables using separate service env mapping, **not** same complete env_file into API and simulator; .env interpolation by compose is operator-owned. No model key in Docker build args or frontend. Use generated random local role passwords under .env; bootstrapping safe idempotent. Separate test DB names/roles, no accidental real environments.

## M3. Setup and test strategy

Phase 01 establishes proposed interfaces (commands below planned, not run now). Prerequisites: Git, Docker Desktop or compatible Docker Compose on Mac Apple Silicon, Node 22, Python 3.12 if developing outside container, working AI Studio API project/key. Docker ARM native images; no x86 emulation if avoidable; target allocated Docker memory ~4–6 GB, PG + API + simulator + one Chromium test at a time, replay capped. Run build and Playwright sequentially if 16 GB memory pressure. Keep local production-like startup with a documented one-command setup from prepared .env:

- `cp .env.example .env` then operator fills unique values and valid API key, or documented first-run bootstrap wrapper creates local placeholders/passwords without committing secrets.
- `docker compose up --build` starts Postgres, runs bootstrap/migrations/seed, launches simulator and API after readiness. One command with preconfigured .env; no external database provisioning. For judge use README and environment template.
- `make check` is proposed single local gate: backend lint/type/schema checks, Pytest unit/integration/security, frontend type/build/lint/Vitest, E2E Chromium, secret scan and git diff review. Phase 01 defines exact per-phase subset.
- Proposed commands after creation: `python -m pytest backend/tests/unit -q`, `python -m pytest backend/tests/integration backend/tests/security -q` against ephemeral DB, `npm --prefix frontend ci`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run test`, `npm --prefix frontend run build`, root `npm run e2e` (script to be defined), `make live-smoke` explicit opt-in using real quota, `make demo`, `make eval` with external manifest. No actual results yet. Document version pins, migration bootstrap and watchdog.

## M4. Main-only Git policy (final user decision)

- Create one private GitHub repository from an empty local project in Phase 01 after approval; main is only active dev branch; original greenfield only, no reuse of previous implementation without organizer approval. Store approved blueprint, docs, required .gitignore and lockfiles.
- Dharaksh owns all changes; start each phase from clean local main synced to origin/main, record starting SHA, scope and expected file list. One active coding agent/session, no concurrent edits. Teammate feedback comes as issues/evidence outside editing. SkyDrive may copy prompts and collect logs only, never approve or blindly push.
- Coding agent completes one phase only. Run exact gates locally; inspect diff, secrets, role grants, no unexpected files or generated binaries. Re-run tests after fixing. Leader approves exact staged set. On success commit descriptive `phase-XX: ...` to main and push directly; no PR/merge by default. User's authorization is phase-level verified push policy, not permission for unrelated destructive or hosted actions. Phase gate report includes before/after SHA, tests, results, known limitations, diff summary and next prerequisites.
- CI on main push: verify install/build, unit DB integration/security, frontend tests, minimal E2E Chromium, secret/dependency checks. Standard Linux runner, cache lockfiles, concurrency cancels obsolete jobs, permissions contents:read. No live API calls/secrets/hidden manifests in automated CI. Confirm green CI before next dependent phase; if CI unavailable use full local proof + log exception; if CI fails stop and fix/revert before proceeding. No repeated "fix forward" phase stacking. Configure GitHub budget/stop thresholds to avoid paid usage [S13].
- Use annotated tags `phase-01-pass` … at verified gates if useful, release tag `level1-rc1` after freeze and `level1-submitted` on exact SHA. No new branches necessary. Backups are git history, remote, redacted exports and optional local git bundle. For bad pushed commit use revert on main, retest and push; never force push, reset published history, or modify release tag without explicit record. No accidental auto-deploy on main push.
- Direct main minimizes coordination cost with one writer, but is not inherently risk-free; CI catches after push and isolation from public deploy matters. Main-only rule can be revisited if organizers require collaborators or a deployment production workflow. No branches/PRs just to appear professional.

# N. Infrastructure and estimated cost

## N1. Required before implementation

| Resource | Needed | Cost / action |
|---|---|---|
| Hackathon registered team and organizer rules | Immediately | Free registration per [S1]; confirmation not done |
| GitHub account/private repo | Phase 01 | existing account; one repo, capacity and private access confirm; free tier with account-specific CI allowance |
| Local Git, Node, Python, Docker/Compose | Phase 01 | local; existing Mac M5 16 GB feasible for modest capped services, performance not tested |
| Google AI Studio developer API key and quota | Phase 01 | check actual availability and free quota. API free tier distinct from app subscription |
| PostgreSQL local | Phase 02 | $0 extra service charge, local disk/RAM; one local instance |
| Second test laptop | Phase 08 | teammate resource, verify OS/Docker compatibility |
| DuckDB | P1 only | local library, no service cost; time/security risk |
| Hosted web service/DB | optional only if required | none created; no paid activation |

Local-first is recommended: one repo + Compose + demo recording + trace ensures reproducibility independently of hosting. No live paid deployment needed according to retrieved public listing (verify portal). If public live URL required, fallback **single Render web service** serving SPA+API and **Neon PostgreSQL** using same app/reader roles and separate DBs if plan/role support confirmed; simulator can run from owner's laptop during demo using only writer credentials. Avoid exposing writer or control API; no separate web/server stacks. Verify hosted DB grants and connection limits, idle behavior, free instance RAM, public access rules, and whether private repo integrations supported by actual account. Render free services idle after 15 minutes and restart roughly a minute later; ephemeral local FS [S14], so not reliable always-on ingest. Neon published free allowance at retrieval: 100 CU-hours/project, 1GB storage/project (aggregate limits), 5GB egress/project, no uptime SLA [S15]. Two database connections in one project do not automatically imply available role administrative privileges; validate rather than assume. Keep hosted edition optional and P1 replay off unless safe persistent snapshot strategy. Reuse existing hosting only if compatible; no credit card or paid tier activation. Alternative if cloud unreliable: documented local demo and backup recording, organizer-confirmed.

## N2. Runtime AI budget (separate from coding-tool allowance)

Gemini developer pricing lists Helium input/output free of charge on available free tier [S8]. Actual project quota may be small, free-tier data may be used to improve products; send only synthetic sanitized data (no secrets, real customer or personal data). Developer API usage does not imply free access to Antigravity or Codex. No account or key switching to evade quota. Model identity and quota are unverified for your account until live smoke.

Planned quota model, not measured:
- 2 smoke investigations plus ~8 development runs, 10 varied fault + 4 healthy/2 missing-evidence cases and ~4 demos/repeats = about 30 run slots. Healthy detection may need 0 LLM calls. At average 6 model requests/run: ≤180 estimated requests, worst cap 240 before aborts (retries counted). Spread across days with per-day/RPM/TPM budget from AI Studio. If quota insufficient, use scripted mocks in CI/development and reserve real API requests for smoke + held-out + demo. Prioritize two distinct real diagnoses, then varied classes.
- Example 6 calls × 3k input and 0.5k output tokens per run: ~18k input +3k output, estimated 540k input +90k output for 30 runs. At retrieved Helium standard paid rates of $1.50/$7.50 per million input/output tokens (including thinking output where billed) that is ~$1.49 hypothetical. Owner-amended theoretical maximum 30×8×24k=5.76M input and a loose output upper envelope of 30×8×4096=0.98304M output → $16.01 at the same historical illustrative rates, but provider may count hidden overhead/thinking differently; this is a planning envelope, not guaranteed spend cap. No paid usage authorized. Free-tier eligible usage $0 API charge within actual quota; stop or degrade explicitly once exhausted. Log actual token billing fields and costs if ever authorized, not raw prompt secrets.
- Keep CI model calls at zero. Monitor private GitHub Actions included usage (GitHub published Free compute allowance may be expressed as dollar-equivalent plus storage; verify account and stop spending; [S13]).
- Total incremental service cost target ₹0 conditional on usable free quotas and local environment; time/effort and existing subscription not free in economic terms. If required quota/hosting not available, ask approval before paying or changing approach; avoid surprise billing.

# O. Phase-wise implementation plan (01–10, gated)

## O0. Tracker reconciliation and operating rules

Latest single-developer tracker totals: Level 1 33 tasks, 28 P0, Dharaksh 22 tasks/50h total, Member 2 6/13h, Member 3 5/12h; Level 2 16 tasks, estimated leader 19.5h, Member 2 7h, Member 3 6h. All not started in tracker on Dec 19. Tracker dates Dec 17–19 are impossible to meet from current greenfield status; preserve task IDs and acceptance criteria, rebase actual dates in §Q. Tracker P1 leader L18 (3h), L19 (1.5h), L20 (2h), L21 (1.5h) total 8h; Member 2 L22 (3h) optional. **L21 basic missing evidence/dependency is required by organizer, so minimum is included P0; only richer visualization/path extras defer.** Tracker has one stale note "Member 3 now has coding tasks"; superseded by user and rest of tracker: no teammate production code edits. Members can test scripts/app and draft docs outside repo; Dharaksh alone edits and pushes. Tracker L01 refers to branches plural; updated to main-only.

Keep `*` takeover rule: after 45–60 min blocker, teammate reports what attempted, evidence, open steps. Leader approves support takeover; mark M with *, original owner remains C and current owner changes N; clear * when handed back. Other teammate independently verifies. No reassignment of coding to teammates and no duplicate edit sessions. Reserve ~5h for overruns/takeovers if possible. If support task not complete, prioritize P0, not silently mark done.

**Coding model advice**: these are planning recommendations, not benchmark scores or verified availability within your Antigravity/Codex accounts. Runtime Gemini Helium is separate from coding models. "Medium/high" means select equivalent effort in the actual UI if available; model aliases Sol/Luna/Terra/Astra and Hydrogen/Helium may vary by tool/plan. Do not assume model capability ranking, quota cost or unlimited use; compare actual one-step gate outcomes and remaining allowance. Use the first available affordable choice with sufficient reliability; high only for difficult security and reasoning defects. One agent only, no parallel fallback. Codex/Antigravity use requires separate user initiation/approval in subsequent phases; none called now. Model order based on workload/scope and allowance preservation, not claimed objective superiority. Complexity ratings below are subjective phase difficulty, not model benchmark ratings.

**Phase duration** estimates are leader task work time with sequential AI assistance, not background wall-clock promises; direct human involvement subset (review, prompts, account/API smoke, tests, gate decisions). Each phase's local verification, commit/push and CI gate included as target; CI wait/agent quota delays may extend them. Phases must not be started until prior gate passes; queue prompts as text only.

### Phase 01 — Project initialization and foundation
- Goal: clean greenfield repo; locked contracts and setup.
- Prerequisites: Phase 00 approval, confirmed registration and synthetic-data plan or clear organizer path; credentials only by owner. Check Model/API availability immediately, before expensive build.
- Tracker: L01, L02, L03. Files: root README/AGENTS/.env.example/.gitignore/compose/Makefile; backend pyproject + contracts/config skeleton; frontend React skeleton, API schema; CI base. No feature implementation beyond health, model smoke and stubs clearly identified.
- Deliverables: main-only private repository, local environment, dependency locks, Phase 00 doc copied, OpenAPI schema contracts, env role-separated plan; actual function-call smoke using API, record model ID, limits/error behavior. Empty repo no unrelated prior code.
- Tests/gate: clean init, dependencies install/build, backend/frontend unit smoke, health, actual provider tool-call request and response, secret check, repo visibility and push CI check. If quota/model unavailable, stop or resolve provider before Phase 04; no pretending mock passes live gate. **G01** passes setup and proven eligible provider or explicit blocker recorded (do not proceed to coding agent integration).
- Time 3.5h, direct 1.5h, complexity 5/10; usage low–medium. Models: Hydrogen medium → Helium medium → Sol medium. Member 3 confirms rules/registration/judge access (L04); Member 2 drafts fault rubric. SkyDrive high suitability for copying exact prompt/retrieving logs, not credential or Git approval.
- Risks: package mismatch, API project quotas, private repo access. Fallback lock known compatible versions, local only, verify account-specific free model. Stop on registration invalid.

### Phase 02 — Database and synthetic live data platform
- Goal: actual live LogiFlow with two distinct faults and normal baseline.
- Depends G01. Tracker L05,L06,L10. Files: bootstrap role SQL, migrations/logiflow and app, logiflow simulator/pipeline/seed/contracts/metrics/transforms, isolated simulator CLI, real DB fixtures.
- Deliverables: separate DBs/roles, real event ingestion; batch run metrics, version history, real transformation fault and schema mismatch; reproducible seed, baseline and reset. IDs/cutoff consistent.
- Tests/gate: fresh migration, idempotent seed, multiple actual batch windows, count reconciliation, T01/T02 mechanism changes and normal baseline; actual reader denied write as soon as role exists; no ground truth in inspectable source. **G02** live source evidence verified by independent query.
- Time 8h, direct ~2h, complexity 8/10; usage high. Models: Helium high → Sol high → Terra high (only if accessible). Member 2 independently examines baseline/actual counts, Member 3 checks dataset assumptions. SkyDrive medium for logs/test transcription only, developer reviews SQL and roles.
- Risks: synthetic script outputs predetermined labels, wrong counts, migration cross-run; fallback narrow entities and simple transformation, never reduce real data operations.

### Phase 03 — Anomaly detection and investigation tools
- Goal: actual abnormal signal classification and safe reusable evidence tools.
- Depends G02. Tracker L07,L14,L16 and detector portion of L08. Files monitor/catalog/detector, agent/tools/contracts, db/source_reader, policy/security, additional simulator faults.
- Deliverables: baseline/robust threshold, classification/severity, signal dedup; tool registry with fixed typed queries; T03/T04/T05 real mechanisms; read-only proofs, tool results with provenance. Terminal signals observable.
- Tests/gate: normal/healthy surge, missing windows, true anomalies on first two mechanisms, queries match actual rows, SQL parameter and role denial/injection, bounded tool outputs. Additional five fault mechanisms produce real observations by G07; if T03–05 late, finish integration before G07, preserve tracker P0. **G03** detector and tools pass security and detection tests.
- Time 9h, direct ~2h, complexity 8.5/10; usage high. Models: Helium high → Sol high → Astra high (if accessible). Member 2 checks counts/tools and prepares L17 held-out design; Member 3 verifies role boundaries. SkyDrive medium for repetitive test runs/log harvesting; low for diagnosis policy.
- Risks: false alarms, tools too scenario-specific, schema drift. Fallback thresholds plus robust contextual checks and fixed templates; no arbitrary SQL.

### Phase 04 — Autonomous AI investigation agent
- Goal: observable real Gemini function-call loop, two distinct causes.
- Depends G03 and provider smoke. Tracker L08 remainder, L11. Files agent/provider.py loop.py prompts.py budget.py contracts.py, monitor/coordinator, metadata persistence and CLI.
- Deliverables: bounded provider abstraction; signal only; model autonomously chooses approved tools; typed hypotheses, alternative checks and structured draft/report; trace and budget accounting; no remediation.
- Tests/gate: scripted provider cases, malformed tool/JSON, quota/timeout, cancellation, real T01 and T02 diagnoses with actual evidence and tool selections. Compare manually verified query facts (before final confidence engine); Member 2 logs L09. **Interim G04** demonstrate 2 distinct genuine diagnoses, write denial and manageable quota; Member 3 L12 review, Dharaksh L13 GO/NO-GO (final decision formalized after G05). If live proof absent, freeze UI/P1, fix critical path; no claim of qualified submission.
- Time 6h, direct ~2h, complexity 9/10; usage very high. Models: Helium high → Sol high → Terra high. SkyDrive low except paste/read logs, no autonomous gate approvals.
- Risks: model loops or unsupported cause; fallback shorter context/tool schemas, strict request cap, inconclusive if insufficient; not hardcoded.

### Phase 05 — Evidence verification and confidence engine
- Goal: final verified report, validated claim IDs, deterministic heuristic.
- Depends G04. Tracker L15; minimum missing/alternatives/path part of L21. Files evidence/ledger.py validator.py confidence.py report.py, claim/diagnosis migrations, tests.
- Deliverables: provenance/record refs/hash, typed claim validation, score formula and cap, causal chain and uncertainty, contradiction/alternative checks, stable report contract. Optional snapshot/replay and enhanced challenger deferred until P0 gates with available time, not required before UI.
- Tests/gate: fake/mismatched evidence rejection, repeated evidence dedup, high/low score constraints, missing and contradictions, audit consistency; re-run 2 real cases with verifier; independent Member 3 checks L15 and final G04/G05 read-only/usage/ground truth. **G05** defensible diagnosis or explicit abstention; no unsupported accepted root claims. If failed do not start Phase 06.
- Time 3h P0, direct ~1.25h, complexity 9/10; usage high. Models: Sol high → Helium high → Astra high. SkyDrive low; developer reviews invariants manually.
- P1 add-on (after G07 and only before freeze): L19 1.5h snapshot/version; L18 3h replay; L20 2h challenger; L21 1.5h richer chain/missing UI. Member 2 L22 evaluates paired cases (3h). Do not let P1 create extra gate dependencies for P0.
- Risks: heuristic mistaken for probability, output claim unsupported by actual data, ambiguous score. Fallback reduce free-text, require typed verified facts, abstain.

### Phase 06 — Frontend and investigation dashboard
- Goal: minimal usable console, no separate website.
- Depends G05. Tracker L23. Files frontend/src app/routes/components/features/api/types/styles; evidence/detail and trace components; tests.
- Deliverables: overview, incident detail and evidence explorer from real API (polling), classification/status, verified report, alternatives/causal path/missing evidence, stale & error states, report export.
- Tests/gate: typecheck/build/UI tests, actual backend value matching, responsive/keyboard basic tests, live status updates, no mock data displayed in live mode. **G06** one real end-to-end dashboard scenario. Member 2 reviews readability, usability; Member 3 drafts presentation diagrams/docs. SkyDrive high for repetitive screenshots/prompt copies and checking responsive pages; low for design decisions.
- Time 3h, direct ~1h, complexity 6/10; usage medium. Models: Hydrogen medium → Helium medium → Luna medium if accessible. Risks: overdesign, crowded UI, stale state; fallback minimalist one-page + detail drawer, no library additions.

### Phase 07 — End-to-end integration and security
- Goal: one-command setup and integrated P0; freeze candidate.
- Depends G06, complete T03–05. Tracker L24,L25. Files compose/Makefile/CLI, e2e, security tests, docs/runbook, CI, configs. Consolidate actual fault set and startup/role isolation.
- Deliverables: clean compose setup, actual 5 mechanisms, API/UI integration, denial tests, no labels/secret exposure, restart handling, no remote mutation, CI green, reproducible demo controls.
- Tests/gate: clean DB bootstrap, all unit/integration/e2e/security tests, T08/T09 explicit proof, T06/T07, known/provider failure modes. Member 2 L26/L28 usability/injection and clean install, Member 3 independent confidence/read-only check. **G07** no P0 missing and no high/critical security defect; one-command setup verified and two distinct actual model diagnoses. Only now consider P1 if schedule permits. No paid hosting.
- Time 5h, direct ~2h, complexity 8.5/10; usage high. Models: Sol high → Terra high → Helium high. SkyDrive medium for check commands/collecting logs, not security judgments. Risk hidden integration bugs; fallback cut P1/cloud; retain actual backend CLI plus light UI, fix blockers.

### Phase 08 — Independent testing and benchmarking
- Goal: honest held-out evidence and evaluation, not generated metrics.
- Depends first independent checks after G04/G05, full final candidate after G07. Tracker L09, L12/L13, L17, L26, L27,L28 (and L22 only P1). Files eval baseline/runner/metrics, docs/evaluation, redacted reports, test evidence. Hidden manifest outside runtime.
- Deliverables: independent results by test ID, denominators, exact baseline vs agent, trace, latency/API consumption, missing evidence, negative controls; clean install second laptop. Member 2 executes/benchmarks; Member 3 grades cause/evidence and security; Dharaksh fixes code only, decides go/no-go; no teammate code edits.
- Tests/gate: §L targets and minimum real proofs; record all results including failures, invalid cases reasons, unrun not pass, quota limits. **G08** no critical blocker or unsupported accepted claim; honest evaluation report even if accuracy target misses; leader explicitly accepts reduced non-safety target or returns to Phase 09. No hidden-answer-based tuning.
- Time leader ~0.5h tracker GO/NO-GO action (plus review/fixes mostly in P09; allow extra 1–2h if required); direct ~0.5h, team 5–7h across earlier/final runs; complexity leader 5/10, overall 8/10; usage low for code, medium–high runtime API. Models for defect triage/script: Hydrogen medium → Sol medium → Helium medium. SkyDrive high for mechanical result table and artifact gathering; never grades evidence automatically or invents results.
- Risks: test leakage, tiny sample, quota; prioritize core live/negative gates and report denominator, do not claim broad accuracy.

### Phase 09 — Bug remediation and release freeze
- Goal: stop new features; fix only reproducible P0/security and release candidate.
- Depends G08 or reproducible failures; tracker L29. Files exact affected modules, regressions, phase gate release notes. Freeze Dec 23 noon. No P1 after freeze.
- Deliverables: fix P0 blockers, regression tests, rerun gates; verify clean worktree, CI, release tag and local backup, final benchmark rerun affected cases without erasing initial results.
- Tests/gate: full check, live targeted smoke, evidence/read-only proof, known limits, source checksum, clean install; **G09** all non-waivable requirements green, final tag/SHA. Any security failure/no actual live agent means no honest readiness claim.
- Time 3h, direct ~1.5h, complexity 7.5/10; usage medium–high. Models: Helium high → Sol high → Terra high. Member 2 reproduces verified bugs/retests, Member 3 updates docs/evidence. SkyDrive medium for repetitive runs, leader selects fixes. Risk last-minute regressions; revert failing commit, keep working P0.

### Phase 10 — Documentation, demo and Level 1 submission
- Goal: complete validated artifact and access before 18:00 Dec 24.
- Depends G09. Tracker L30,L31,L32,L33. Files README, design document ≤4 pages (export PDF), docs/evaluation, usage declaration, diagram, trace/report example, slide deck and demo backup (links outside repo if large), attribution, release notes and receipt reference.
- Deliverables: exact judge-accessible GitHub link, presentation link, official formats verified; one-command instructions, synthetic disclosure, reasoning/tool traces and redacted benchmark; live demo rehearsed, video backup, final SHA. Member 3 checks official rules/access/link presentation and final docs; Member 2 rehearses/reset/backup and independent clean setup; leader commits docs and submits.
- Tests/gate: second device/account opens required links with expected visibility, README works, no secrets or hidden labels, exact tested SHA, presentation accurately reflects results, submit and save receipt. **G10** actual acceptance/receipt before deadline, not just upload. No Level 2 work until qualification.
- Time leader 1h tracker submit action (+ docs integration if teammates deliver early), direct ~1h, complexity 4/10; usage low. Models: Hydrogen medium → Luna medium → Sol medium for docs formatting only. SkyDrive high for copy/paste, PDF/link verification, collecting evidence and repeated checklists; user explicitly reviews/submits/authorizes sharing, no blind upload or repository visibility change. Risk inaccessible links or late upload; use internal deadline 5h59 buffer, backup local assets; never submit fake claims.

## O1. Phase summary and prompt queuing

| Phase | Leader P0 work | Direct human estimate subset | Complexity | Use SkyDrive for... | Coding effort |
|---|---:|---:|---:|---|---|
| 01 | 3.5h | 1.5h | 5 | prompt copy/test log | medium |
| 02 | 8h | 2h | 8 | log/command collection | high |
| 03 | 9h | 2h | 8.5 | repeated checks | high |
| 04 | 6h | 2h | 9 | trace collection only | high |
| 05 | 3h | 1.25h | 9 | minor routine | high |
| 06 | 3h | 1h | 6 | UI review/screenshots | medium |
| 07 | 5h | 2h | 8.5 | repetitive suite/logs | high |
| 08 | 0.5h | 0.5h | 8 overall | result formatting | low–medium |
| 09 | 3h | 1.5h | 7.5 | regressions | medium–high |
| 10 | 1h | 1h | 4 | docs/link checklist | medium |
| Total P0 | **42h** | **14.75h** | — | — | — |

The direct human subset is a rough planning estimate, excludes interruptions, learning/debugging surprises, waiting for agent/CI, and independent teammate time. Even AI-assisted phases require active verification; don't assume 27.25h of remaining work can be unattended. Queue only the next single phase prompt ready to paste and perhaps 1–2 subsequent drafts **without execution**; each prompt depends on prior report/start SHA. Never batch execute all ten phases without gate checks. Use high effort only when correctness/security demands it and medium if adequate. No Codex/Antigravity delegation took place in Phase 00.

# P. Level 2 preparation only

Organizer [S1] complete solution asks for recommendation with risks, impact, validation and rollback and human approval. Actual execution prohibited. Architectural provisions only:
- Versioned diagnosis and evidence contracts already support references; add optional `RemediationProposal` later with proposal_id/diagnosis_id, evidence refs, alternatives, prerequisite, intended change text (not executable), impact counts from read-only queries with assumptions, risk band and reasons, validation approach with measurable conditions, rollback considerations and confidence/missing evidence.
- App metadata only `ApprovalDecision`: pending → approve/reject/send_back; actor, timestamp, version, immutable event and scope. No action runner; approve never applies code/config/data/infrastructure changes. Approval package JSON and human-readable export. Keep read-only adapter unchanged; if insufficient diagnosis no unsafe recommendation. Add proposed policy and regression tests after qualification.
- Reuse same repository/main and gated phases 11–17, conditional on qualification, with updated official requirements and schedule. Tracker F01–F16 retained: recommendation/impact, risk/options, validation/rollback, approval UI, independent review, full integration, docs/demo/final submission. Prior 19.5 leader hours + 7h and 6h teammates; do not commit to this before actual qualification and new official final statement. December 25–29 conditional timeline verified in portal; final on Jan 5 venue statement unknown. No Level 2 modules or tables created in current phase.

# Q. Execution readiness and final verdict

## Q1. Critical path

Registration/rules + API entitlement → Phase 01 contracts/provider smoke → real LogiFlow data + roles → detector & bounded tools → live agent two distinct causes → verified evidence/score → minimal dashboard → integrated security/read-only clean install → independent held-out grading → fix/freeze/tag → verified repo + presentation and submission receipt.

**Non-negotiable:** live actual evidence, autonomous tools, read-only, genuine held-out/reproducibility, actual submission access. P1 may be removed wholesale; hosting optional, visual polish last. Never cut proof/security to chase a shiny demo.

## Q2. Rebased timeline (IST)

This is a tight plan anchored to evening Dec 19, not the obsolete tracker milestones. Leader P0 42h, P1 8h, with rough additional reserve ideally ≥5h. The below assumes approval soon and uninterrupted 10h days on Dec 20–22; no assumption that you actually have this available. Time estimates include active agent-run/test windows, not exact clocked labor; actual agent rate limits or lengthy CI can move the schedule. Never sacrifice sleep or ignore college/health; if hours unavailable cut optional work and escalate limitations.

| Date | Leader critical path & allocation | Member 2 | Member 3 | Milestone/gate |
|---|---|---|---|---|
| Dec 19, tonight | Verify registration/organizer issue; after approval 1.5h of P01, environment/account/repo preparation | Draft test rubric & baseline approach | **L04 urgent** verify registration, rules, synthetic/hidden inputs, private judge access, deadlines, official format | Registration by 23:59 IST; Phase 00 approval; G01 partial only |
| Dec 20 | Remaining P01 2h + P02 8h | Independently inspect generator and first fault mechanism, normal baseline, plan hidden variation | Confirm official responses and document assumptions, review roles | G01 + G02; real source/transform evidence |
| Dec 21 | P03 9h + P04 initial 1h | Prepare L17 held-out cases and baseline (test labels outside runtime); tool/security checks | Evaluate role denial, verify observed evidence and docs skeleton | G03 + begin G04; P0 five fault mechanisms designed |
| Dec 22 | P04 remaining 5h + P05 3h + P06 first 2h | L09 independent real diagnoses, test runtime trace and quotas; negative controls | L12 GO/NO-GO proof, L15 evidence/confidence independent check; draft deck/design | G04/G05 by end of day (go/no-go); UI partial |
| Dec 23 morning before 12:00 | P06 remaining 1h + P07 5h (requires early start or prior progress; if not green at noon, freeze features and finish only mandatory fixes) | L26 security/usability + L28 clean install; run remaining held-out cases | L27 grading, compare trace and evidence, L30 docs/presentation draft | Feature freeze 12:00; G06/G07; no P1 if not already green |
| Dec 23 afternoon | P08 decision 0.5h + P09 initial ~2h (+ available reserve for integration blockers) | Re-test fixes, clean run, begin demonstration rehearsal | Finish evaluation and presentation/design/usage declaration | G08 + candidate remediation; tag when green |
| Dec 24 before 18:00 | P09 final 1h + P10 1h + nominal 3–5h contingency where available, buffer for CI, link access and submission | L31 demo reset/rehearse/backup recording | L32 independent submission verification/link access and docs | G09, G10 by 18:00; planned official cutoff 23:59 |
| Dec 25–29 conditional | Only if qualified: separately approve L2 plan; no preemptive work | Conditional F tasks | Conditional F tasks | L2 working deadline Dec 29 18:00 internal, verify portal |
| Jan 5, 2027 | On-site final if selected; statement at venue [S1] | Coordinate team attendance | Confirm venue logistics | Not the same as Dec Level 2 submission |

P0 leader allocation 1.5 + 10 + 10 + 10 + 8.5 + 2 = 42 hours. P1 would add 8 actual estimated hours *plus* test and QA burden, therefore **default defer full DuckDB replay and enhanced challenger** unless G07 is ahead of schedule and remaining P0 validation and reserve are unambiguously protected. Basic alternatives and dependency path remain P0. If approval late until Dec 20, add 1.5h to later days or reduce optional effort; if real availability <~42h critical task estimate, stop promising all tracker P0 feature breadth, inform user and renegotiate scope with organizer rather than silently declaring done.

## Q3. Parallel teammate task queue

| Owner | Start now / independent of code | After G02/G03 | After G04/G05 | After G07/Freeze | Dec 24 |
|---|---|---|---|---|---|
| Member 2 (planned 13h L1 incl optional) | L17 held-out rubric, baseline metrics, case design with separate labels; track time | independent data/tool checks; T01/T02 mechanism evidence | L09 real tests, count/trace/API usage; T01–T05 variants, healthy control | L26 testing, T08/T09; L28 clean second laptop; P1 L22 only if shipped; retest bugs | L31 demo rehearsal/reset + backup recording |
| Member 3 (planned 12h L1) | L04 official rule/registration confirmation and exact submission format; draft design/slide outline | independent permissions/hidden label audit; grade plan | L12 GO/NO-GO proof and confidence verification; T06/T07/contradiction grading | L27 held-out evaluation and L30 design/presentation/usage docs, accurate result table | L32 independent submission link/visibility/checklist |

Teammates are legitimate research, QA, documentation/demo contributors; maintain evidence of effort and authorship, organizer-specific contribution expectations and rights. Do not add production repo write permissions; provide test-only release/build access or approved read-only clone/archive as needed. If user wants no code shared with teammates whatsoever, black-box tests using local/hosted demo and packaged release are possible, but cannot honestly claim independent clean clone/L28 unless actual independent access is granted. Since judges need repo access and teammates need reproducibility, agree controlled read access/export, keeping GitHub editing exclusive. Check IP and licenses before any future commercialization; team leadership does not prove exclusive ownership.

## Q4. Dependency-ordered implementation queue

1. P01 setup/role/schema contracts/API provider smoke.
2. P02 actual data pipeline, generator, role grant, two fault mechanisms.
3. P03 safe query tools, detector, remaining fault mechanisms.
4. P04 real provider orchestration and 2 distinct diagnoses.
5. P05 verifier/score + independent proof. Stop if real diagnosis/security unavailable.
6. P06 minimum dashboard, actual app data.
7. P07 integration, security, one-command clean setup. P1 only when safe and early.
8. P08 independent test baseline/report, no hidden answers in runtime.
9. P09 fix/regression and freeze.
10. P10 docs + demo + verified authorized submission. Stop pending qualification.

## Q5. Minimum viable submission and contingency

MVS is actual live pipeline + at least two distinct true tool-driven diagnoses demonstrated against real generated evidence; five basic tracker P0 mechanisms implemented/tested as time/quota permit; actual negative-control, missing evidence/injection and write-denial tests; generic reusable tools; evidence-linked causal chain, confidence heuristic, alternative checks; simple working UI and/or CLI evidence, one-command local setup and judge-accessible repo/presentation, design doc ≤4p, actual usage/trace and honest test report. User-approved reduction only if organizer permits: prioritize two distinct mechanisms and fully tested safety over five unreliable ones; label missing tracker P0 tasks as not completed, not PASS. The public rules require generalization, no known incident hard-coding; a canned two-example demo alone is not enough. If no two genuine diagnoses, if read-only breached, or if root claims fabricated, **NO-GO** for claiming successful solution.

At first slip:
- Drop full replay, extra challenger rounds, richer visual graph, hosted URL if not required, extra styling immediately. Keep minimum dependency chain and contradiction handling.
- If G04/G05 not passing by Dec 22, pause all UI beyond basic CLI/API proof; salvage actual generic investigation and rigorous evidence first.
- If G07 incomplete by noon Dec 23, freeze optional features. Fix P0 correctness/security only. Use local install and backup; do not add paid infrastructure.
- If quota exhausted: mock for deterministic tests only; reserve real calls for final smoke/demo after verified reset; recorded actual trace clearly disclosed. No quota evasion or invented live proof.
- If private judge access unresolved, use organizer instructions; owner decides any visibility change explicitly. Don't make private repo public without approval. If organizer requires data adapter other than synthetic and can't complete, revise/no-go honestly.
- If time at risk Dec 24 14:00, freeze tested commit and begin official upload, preserving at least four hours before internal target. Verify accessible links and receipt. Don't trade safety for deadline.

## Q6. Go/no-go and unresolved decisions

| Gate / decision | Status at Phase 00 | Owner/action |
|---|---|---|
| G00 architecture/contracts written A–Q | Complete design | Dharaksh review/approve |
| Team registration by Dec 19 23:59 | **Unknown / urgent blocker** | Dharaksh or Member 3 verify registered team now |
| Organizer accepts synthetic continuously generated platform, allowed investigation/replay, hidden evaluation interface | **Unconfirmed / critical** | Member 3 use organizer contact/portal; no fabricated acceptance. Confirm if supplied data or GCP required. |
| Exact Level 1/Level 2 portal dates, files, stage-specific deliverables, judge access/private repo | Working dates from tracker; public listing corroborates requirements but not these exact timestamps/visibility | Member 3 verify; start with private; do not disclose or change visibility without owner |
| Model entitlement/key/actual free RPM, TPM, RPD and live tool smoke | Unverified; docs confirm capability/free listing, no account check | Phase 01 Dharaksh set project caps, smoke; resolve before core agent |
| Schedule / 42h leader P0 + reserve | Aggressive, availability unconfirmed | User decide available hours; cut optional work, verify |
| Model coding tools/effort access | Unverified account labels/quotas | User chooses from recommendations, one agent only; no automatic delegation |
| Teammate testing access | Needs explicit controlled method | Confirm test build/read-only clone/archive, no code editing; obtain genuine evidence |
| DuckDB replay | Conditional P1; default deferred | Only implement if G07 early, official replay acceptable, safety and time verified |
| Deployment | Local-first; cloud optional | Do not create resources; reconsider only if required |
| Benchmark target/score thresholds | Proposed, not tested | User approve as internal targets; adjust only with documented validation and separate held-out rerun |
| Future IP, commercialization | Unresolved but not immediate blocker | Review organizer/license/contributor terms before commercialization |

### Phase 00 checklist

- [x] A: official public statement/rules researched; working requirements and unconfirmed portal details distinguished.
- [x] B: priority/competitive scope and limitations established.
- [x] C: one stack and documented current free-tier/provider assumptions.
- [x] D: system/component/data flow and sequence architecture.
- [x] E: synthetic live platform and five real fault mechanisms, hidden truth isolation.
- [x] F: logical database, roles/views, migrations, seed/reset, retention.
- [x] G: bounded agent + tools/contracts, state, retries and fallback.
- [x] H: evidence model, structured validation, heuristic confidence, P1 enhancements.
- [x] I: demo-oriented screen and status design.
- [x] J: API contract, states, validation, poll and error handling.
- [x] K: security/read-only/failure controls and tests.
- [x] L: benchmark design and independent evaluation, no fabricated results.
- [x] M: repository structure/main-only workflow and CI plan.
- [x] N: architecture/cost plan and quota gate.
- [x] O: preserved phases 01–10 + tracker mapping/model/effort/roles.
- [x] P: Level 2 architecture only, conditional.
- [x] Q: rebased timeline, go/no-go, contingency and remaining approvals.
- [ ] Registration, organizer synthetic/hidden data and private judge access confirmed.
- [ ] Actual developer API access/quota and live smoke (Phase 01).
- [ ] User accepts compressed P0 schedule and approves Phase 01.
- [ ] Implementation and benchmarks (deliberately not run in Phase 00).

## FINAL READINESS VERDICT

**Phase 00: PARTIAL overall.** The technical blueprint is complete enough to implement, and planning sections A–Q are complete. Do not label the whole phase PASS while registration, official synthetic/hidden format and repository access, actual model quota, and schedule availability remain open. An appropriate conditional GO is Phase 01 after user approval and registration confirmation, while Member 3 obtains written organizer clarification; no major implementation investment until synthetic/live-interface rules and actual API smoke are resolved. If organizer disallows the chosen approach or team isn't registered, stop/replan rather than pretend readiness.

**Decisions made in this blueprint without express prior user instruction:** local-first single API + independent simulator, PostgreSQL two logical DBs with curated reader views, Python 3.12/PostgreSQL 18/Node 22 major baselines, Gemini Helium default subject to smoke, polling not streaming, no arbitrary SQL, exact initial metric/score thresholds and budgets, local-only operator control, optional DuckDB and enhanced challenger, default P0-only schedule and internal benchmark targets. These are rational design decisions, not verified implementation outputs; approve or correct them before Phase 01. User already finalized private main-only single-agent direct verified pushes; no need to re-ask that choice, but judge visibility rules still govern submission.

**Explicit approval requested:** (1) greenfield stack and P0-only default, (2) local-first/non-paid approach and budget limits, (3) acceptance of internal thresholds and aggressive schedule or revised available hours, (4) controlled teammate test access, (5) authorization to initiate Phase 01 only after current blockers cleared sufficiently. No action taken on GitHub, paid services, hosting, implementation agents or Phase 01.

---

# Source and traceability register

All web references consulted 19 December 2026. External claims above are paraphrases; current pricing/limits may change. Account-specific quota and official authenticated portal were not inspected.

- **[S1] Organizer listing:** IIT Madras / Unstop, IITM FedEx SMART Center Hackathon (Shaastra FedEx Hackathon 2027). https://api.unstop.com/hackathons/shaastra-fedex-hackathon-2027-iit-madras-1866058 — public Level 1 / Level 2, rules, registration, deliverables, final venue date. Exact round stage times/private visibility not exposed in retrieved listing.
- **[S2] Datadog Bits investigation docs:** https://docs.datadoghq.com/bits_ai/bits_investigation/investigate_issues/
- **[S3] Sentry Seer docs:** https://docs.sentry.io/product/ai-in-sentry/seer/
- **[S4] Dynatrace root cause analysis:** https://docs.dynatrace.com/docs/dynatrace-intelligence/root-cause-analysis
- **[S5] Vite getting started / Node compatibility:** https://vite.dev/guide/
- **[S6] shadcn/ui Vite setup:** https://ui.shadcn.com/docs/installation/vite
- **[S7] Gemini API function calling and models:** https://ai.google.dev/gemini-api/docs/function-calling ; https://ai.google.dev/gemini-api/docs/models
- **[S8] Google Developer API pricing and rate limits:** https://ai.google.dev/gemini-api/docs/pricing ; https://ai.google.dev/gemini-api/docs/rate-limits — actual project quota via AI Studio, model free-tier listings and data-use limitations.
- **[S9] PostgreSQL privileges / roles / timeout:** https://www.postgresql.org/docs/18/ddl-priv.html ; https://www.postgresql.org/docs/current/database-roles.html ; https://www.postgresql.org/docs/current/runtime-config-client.html
- **[S10] DuckDB security:** https://duckdb.org/docs/stable/operations_manual/securing_duckdb/overview — constraints and untrusted SQL warning.
- **[S11] FastAPI container guidance:** https://fastapi.tiangolo.com/deployment/docker/
- **[S12] Vitest and Playwright setup docs:** https://vitest.dev/guide/ ; https://playwright.dev/docs/intro
- **[S13] GitHub Actions billing and allowances:** https://docs.github.com/en/billing/concepts/product-billing/github-actions ; https://docs.github.com/en/billing/reference/product-usage-included
- **[S14] Render free compute limits:** https://render.com/docs/free
- **[S15] Neon free plan allowances:** https://neon.com/docs/introduction/plans
- **Project inputs:** user-supplied Phase 00 master prompt (Pasted text(2).txt), 19 Dec single-developer tracker (Custodian_Hackathon_Team_Tracker_Single_Developer.xlsx), startup-to-hackathon planning context (Pasted text.txt), and user's finalized main-only/private-repo/one-agent decision. Read the tracker task definitions and Test Lab, no edits made. The prior plan's early milestones are planning records, not completed work.

**STOP. Phase 01 has not begun.**

## Owner-approved final Level 1 qualification amendment

24 December 2026 IST. The final consolidated completion authorization permits twenty
additional owner-only development investigations under a new immutable checkpoint,
and a separate fourteen-case independent-evaluation allowance. The original ten-case
checkpoint and every historical record remain unchanged. Preparing the evaluation
mechanism grants no permission to execute blind evaluation during this completion task.

The owner-approved production application daily maximum is thirty, conditional on
actual authorized provider capacity. The default remains twelve. Admission continues
to enforce provider quota, accounted requests, RPM/TPM and three protected demonstration
requests. This bounded authorization supersedes the earlier twelve-operation application
ceiling and its conservative planning allocation for this qualification. It grants no
external quota increase, paid usage, credential switching or other resource increase.
A subsequent explicit owner approval raises public imported admission to six per
rolling 24 hours, independently of the increased application allowance. Per-job limits, read-only permissions, retention,
storage admission, immutable evidence, historical tags and the PAUSED continuation remain.
All non-evaluation Level 1 submission preparation is authorized. Independent blind
execution, portal submission and Level 2 remain excluded.

The implementation retains three accounted production verification operations at the
default twelve-operation application ceiling. An elevated authorized ceiling permits
one additional accounted recovery verification, with a four-operation verification
maximum. Every probe still consumes the unchanged provider/application ledger and
respects the protected reserves. This is a bounded implementation allocation within
the owner-approved allowance and supplies no external quota increase.

The owner separately authorizes the existing default Groq profile for hosted native
and custom qualification, with six new external operations in aggregate. Hosted Groq
is explicitly opt-in, default-profile production only, no fallback or owner authority,
and guarded by an append-only lifetime count of hosted production operations. Local
Groq dispatch pauses during this checkpoint. Combined actual project/organization
accounting and all three demonstration reserves remain required. No other hosted
credential profile or provider authorization is implied.
