# CUSTODIAN Level 1 design

24 December 2026 IST. Four-page design source. Each numbered section occupies one PDF page.

## 1. Architecture and investigation boundary

Custodian is a read-only incident intelligence advisor. LogiFlow continuously ingests
synthetic tracking events, validates contracts, transforms records and builds downstream
observations. PostgreSQL 18 separates monitored source data from investigation metadata.
FastAPI serves a compiled React/TypeScript dashboard, admission and report APIs.
The existing Gemini SDK and Groq HTTP adapters provide genuine model execution.
The optional xAI adapter remains unqualified and unused in current qualification.

Native signals originate from finalized source windows. The detector compares bounded
baselines, distinguishes incidents and benign conditions, groups related signals and
records domain, severity and observed impact. Imported incidents retain their supplied
provenance, pinned snapshots and cutoff. They share the existing worker, ledger,
request accounting, deadlines, persistence and independent confidence policy.

A single worker collects initial evidence, chooses reusable playbooks and exposes only
bounded read-only retrieval. The model develops hypotheses, selects tools, interprets
causal evidence and assesses rivals. Host readiness controls synthesis. Missing support
can trigger targeted follow-up or honest abstention. Traces record tools, returned
evidence, hypothesis updates, retries, loopbacks, cancellation and final assessments.

Only the simulator holds source-writer credentials. Investigation readers receive SELECT
on curated observe views. Metadata credentials write application records. Bootstrap
credentials stay in the offline migration service. No agent tool executes arbitrary SQL,
shell commands, network fetches, repository edits or remediation. Human review ends Level 1.

## 2. Evidence contracts and framework extensibility

Native collection uses versioned hybrid playbooks, captured source facts and dependencies.
Imported tools discover snapshot paths and components, read bounded file segments and
retrieve typed check, execution, dependency, policy and fact records. Contextual logs,
configuration, source data, repository snapshots and past incidents retain file identity,
original and sanitized hashes, retrieval identity and observation time. The host completes
required evidence rosters through the same counted, read-only capture path.

Nine evidence inventories cover pipeline, contract, transformation, GCP-service, access,
configuration, dependency/API, quality and application domains. An unfamiliar domain uses
the generic inventory. To add a class, extend the inventory/playbook mapping and supply
supported typed observations. Add positive, contradictory, healthy and insufficient-data
regressions. A new causal primitive requires explicit source operands and verifier tests.
No incident identifier, component name or expected answer selects a diagnosis.

The imported model contract selects captured check and fact references, predicates,
mechanism and independently evidenced rivals. A deterministic compiler constructs internal
claims from those explicit selections. Foreign, missing, ambiguous or incompatible
references are rejected. Rejected proposals and their selected captured records accompany
bounded repair. Original public output, translated draft, policy and result hashes remain
separate immutable records. Public rationale is distinguished from host-verified claims.

Supported causal primitives compare instrumented required and observed source facts.
Arbitrary code, SQL or cloud behavior requires suitable observations. Unsupported semantics
and missing scope retain uncertainty. Supplied cloud exports retain supplied provenance.

## 3. Independent verification, security and judge access

The host checks canonical integrity, reference identity, source scope, typed operands,
quantitative reconciliation, cause-before-effect ordering, time-valid dependencies,
producer ownership, affected output, baseline, negative controls and alternatives.
A component label alone is insufficient. Confidence weights mechanism 30, time 20,
dependency 15, corroboration 20 and alternatives 15. Contradictions and missing evidence
apply penalties and caps. Selection requires all causal gates, at least 70 and a
fifteen-point margin. The model supplies no accepted confidence value.

Reports present a concise diagnosis, affected component, scoped impact, evidence,
claim decisions, causal chain, alternatives, missing information and actual usage.
JSON, readable reports and traces project the same immutable result. Original execution
state remains distinguishable from subsequent assessments and retained history.

Secrets and recognizable sensitive data are masked before dispatch and export. Untrusted
logs, source content and prior model proposals remain data. Injection flags are heuristic.
Snapshot validation rejects traversal, unsafe file types, oversized input and unapproved
network paths. Source-query timeouts and least-privilege roles remain enforced.

The judge workspace starts with Use custom incident data unchecked. Neutral samples
use server-owned authorized provider access. Custom uploads require the dedicated import
capability. Secure, HttpOnly, SameSite-strict cookies isolate session records. Public
requests cannot select owner allowances, credential profiles or administrative authority.
Admission enforces session, public, provider and retained-storage bounds.

## 4. Reproducibility, measured qualification and limits

Per-job ceilings remain eight external operations, twelve tools, 24,000 input tokens,
2,000 gathering output and 4,096 synthesis/repair output and thinking. Deadlines remain
300 seconds with sixty-second provider timeouts clipped to remaining time. Counting,
retries and model metadata are accounted. One active job, bounded queues, cancellation,
terminal persistence, RPM/TPM/TPD and three protected demo requests remain enforced.
Application allowance may reach thirty only within owner authorization and actual provider
capacity. Public admission is bounded to six imports per rolling 24 hours and two/session.

One-command setup generates fresh private credentials or preserves existing installation
state through additive migrations. Locked dependencies, native simulator seed 20261219,
model identifiers, prompts, captured configuration and policy hashes support reproduction.
Provider output can vary. Exported usage preserves unknown fields and distinguishes
reserved, counted and measured tokens. Private model chain-of-thought is excluded.

Retained genuine T01 and T02 have selected 100/100 host assessments. Phase 09D adds
verified genuine local imported and production sample results. Current qualification
reports list every new case, failed attempt, latency, tool count and provider operation.
Nine-class deterministic qualification, genuine development execution and independent
blind accuracy remain separately labelled. Independent blind evaluation is unexecuted.

The submission package contains the source, this four-page design, genuine and
deterministic evidence packages, traces, usage declaration, demo/fallback instructions
and third-party attribution. Direct GCP integration, arbitrary uninstrumented mechanisms,
independent accuracy and organizer-specific bundle compatibility remain unqualified.
Evaluation and owner portal submission remain subsequent actions. Level 2 is excluded.
