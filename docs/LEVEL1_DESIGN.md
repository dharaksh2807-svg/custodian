# CUSTODIAN Level 1 design

22 December 2026. Four-page design source. Each numbered section occupies one PDF page.

## 1. Architecture and boundaries

Custodian is a local-first incident intelligence advisor. LogiFlow continuously ingests
synthetic tracking data, validates contracts, transforms records and builds downstream
observations. PostgreSQL 18 separates source data from investigation metadata. A
FastAPI backend serves a compiled React/TypeScript dashboard and read-only exports.
The provider is the official Google Gen AI SDK with the verified model identifier
`gemini-helium`. No orchestration framework or vector database is used.

The detector reads finalized curated windows, evaluates robust baselines, groups
related signals and persists incident state. A single bounded worker collects initial
evidence deterministically, follows reusable class playbooks and retrieves targeted
missing categories. Host readiness controls synthesis. Gemini proposes a typed draft.
The host independently verifies identity, operands, arithmetic, temporal order,
dependencies, mechanism, negative controls and alternatives before selecting a cause.

Source authority is SELECT-only on curated `observe` views. The simulator alone holds
source-writer credentials. The metadata role writes application-owned records.
Bootstrap credentials exist only in the offline migration service. No investigation
tool can run arbitrary SQL, shell commands, network fetches or remediation. Human
review is the workflow boundary. Level 2 remains outside this implementation.

## 2. Reusable investigation framework

Hybrid-v4 starts with symptom metrics and dependencies, then gathers execution,
reconciliation, quality controls, changes and bounded targeted evidence. Nine failure
class playbooks and a generic fallback select evidence categories. They do not map
incident identifiers or error strings to answers. The pipeline records collection,
provider, retry, cancellation and verification steps in its durable trace.

The contract extension connects previous/current applied producer manifests,
validator-owned expected schema and actual population/type/violation observations.
A source-origin claim requires a compatible prior population, stable expected digest,
fully matched rejected population, an incompatible applied producer revision and
cause-before-effect ordering. Model text and a revision label alone have no authority.

The owner-defined portable adapter reads pinned, bounded snapshots with provenance,
cutoff and original/sanitized hashes. It supports repository/configuration text and
instrumented telemetry. A narrow deterministic precondition-failure verifier reuses
the confidence policy with independent controls and rival checks. Cloud-export data
remains supplied telemetry. New adapters normalize approved observations. New mechanisms
require typed operands and positive, negative and ambiguous-case tests. Unsupported
code semantics and unfamiliar evidence abstain.

## 3. Verification, security and reporting

Canonical evidence binds query identity, scope, record identities, response digests and
sanitized facts. Claims require unambiguous typed operands. A host-only heuristic
weights mechanism 30, time 20, dependency 15, corroboration 20 and alternatives 15.
Contradictions and missing coverage impose penalties and caps. Selection requires all
causal gates, a score of at least 70 and a fifteen-point margin. No model confidence
field is accepted. Historical drafts and assessments remain immutable.

Reports preserve selected cause, affected component, material claim decisions,
supporting/contradicting citations, alternatives, missing evidence and actual usage.
The dashboard displays the latest immutable assessment separately from the original
execution state. Evidence links expand captured facts. JSON, text and trace exports
project actual records. Operational context retains population/window scope and
potential dependency spread. Unknown business metadata, SLA and ownership remain
unknown without a scoped policy.

Secrets, recognizable personal data and sensitive structured fields are masked before
new evidence dispatch and export. Untrusted text remains data. Injection flags are
heuristic. Snapshot reads reject traversal, symlinks, hardlinks, special files and
URLs. Portable evidence has no outbound model adapter. Source role denial, evidence
integrity and append-only persistence are regression-tested in actual PostgreSQL.

## 4. Reproducibility, qualification and limits

Investigations retain a 300-second deadline, clipped sixty-second provider timeout,
eight external operations, twelve tools, 24,000 input tokens and existing 2,000 gathering
and 4,096 synthesis/thinking limits. One active investigation, bounded queues, cancellation,
RPM/TPM/daily quotas and three protected demo requests remain enforced. Complete-token
counts may be reused only for the exact same serialized request within one immutable
job. Every generation/retry retains independent durable request accounting.

One-command setup creates fresh local credentials exclusively or applies additive
migrations while preserving existing credentials, data and history. Locked dependencies,
seeds, prompt/policy digests and actual immutable reports support reproduction. Unit,
security, PostgreSQL, frontend and browser checks run offline. Public evaluation fixtures
and truth remain outside runtime images. Independent teammate testing remains pending.

Retained genuine T01 has a selected 100/100 host assessment with its original abstention
preserved. The latest genuine T02 gathered typed expected-contract evidence, but both
synthesis operations returned HTTP 503. It honestly remains inconclusive. No genuine
post-correction result is invented. Deterministic public evaluation exercises a narrow
mechanism across nine inventories. It does not establish arbitrary nine-class Gemini
accuracy or direct cloud integration.

The private submission package includes actual reports/traces, usage declaration,
coverage, demo/fallback instructions, third-party attribution and owner checklist.
Organizer bundle interoperability, precise Level 1 approval-package scope and independent
second-machine testing remain open. Submission, visibility and access changes remain
owner actions. Broader causal mechanisms require further implementation and qualification.
