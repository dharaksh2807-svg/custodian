# Phase 09B technical release handover

Phase 09C adds deterministic dashboard import independently of the external AI decision.
See [the import release report](PHASE_09C_IMPORT_REPORT.md). The assessment below is historical.

23 December 2026. Baseline `e30550f3612ee311918024c4b9b51de88b4a405a`, repository
`dharaksh2807-svg/custodian`, branch `main`. Baseline exact-commit CI `51260478073`
passed seven jobs. The remote matched, tracked files were clean and the preserved gap
proposal was the only untracked file. A local editor lock covered single-editor work.

## 1. Feasibility decision

**NO-GO for external provider-backed incident integration within this release.** Stage A
completed within its twenty-minute assessment gate. Technical release preparation
proceeded under the owner's explicit fallback authorization.

The complete owner-supplied problem statement requires a reusable framework and bundle
execution instructions. Arbitrary JSON and direct customer connectivity are not explicit
requirements. The released owner-defined portable format supports normalized snapshots.
Its provider-backed investigation gap remains material if judges require AI execution
on externally supplied bundles. Organizer interoperability is still unconfirmed.

| Inspected boundary | Actual constraint |
| --- | --- |
| Native admission in `db/metadata.py` | Enqueue resolves a native incident/signal, checks fresh `observe.pipeline_runs`, reads the native component catalog and marks captured context synthetic. It cannot admit supplied snapshots truthfully through the current entry point. |
| Tool contracts and gateway | Component arguments are a literal five-component LogiFlow set. Facts and source references bind native run/record UUIDs, metric catalogs and registered query templates. A direct validation probe rejected `warehouse/loader`. |
| Ledger and provenance | `evidence/ledger.py` joins native investigations, incidents, signals and detector baselines. Capture validation checks curated native views, templates, ownership, scope and original serialized responses. Imported file hashes have a different origin contract. |
| Diagnostic and causal verification | Diagnostic references derive from native typed facts and metric identity. The native mechanism roster does not implement the portable bound-precondition predicate. Native `other` is explicitly unsupported. Re-labelling imported checks would misrepresent causal evidence. |
| Portable storage and execution | `portable_workflow.py` is deterministic. Migration 011 requires `usage.provider_requests` to equal zero in persisted portable reports. This is a separate immutable format and verifier. |
| Provider accounting | Existing reservations enforce native running-job identity, execution class, cancellation, deadline and request counts. A new external execution identity must connect to those controls before dispatch. |
| Dashboard ingestion | Existing portable views are GET projections. Authorized upload/paste execution needs an ingestion authorization boundary, request limits and per-case isolation in addition to the core path. |

Reusable pieces include masking, pinned file reads, provider adapters, budgets, the shared
runner lock, confidence selection, native hypothesis/diagnostic logic and the portable
precondition verifier. Those pieces do not yet share an external job/fact contract.
A credible bridge needs versioned admission and origin identity, imported tool/ledger
adapters, typed diagnostic/causal support and isolation/quota qualification. Extending
those boundaries and qualifying a complete path alongside the conditional dashboard
slice cannot reasonably fit the remaining 3.5-hour release envelope. A separate shallow
LLM wrapper would fail the requested iterative evidence and independent-verification
requirements. Runtime implementation stopped at this feasibility gate.

## 2. Delivered technical preparation

- README now describes retained genuine T01/T02 acceptance, current providers, setup,
  portable commands and the external-AI limitation. Current environment documentation
  records the 24,000-token context default and API/owner UID separation.
- Published generated structural JSON schemas for the existing manifest and typed
  telemetry. The format guide explains custom validation, bounds, contextual evidence,
  unsupported inputs, provenance and the local metadata-credential boundary.
- Added two public synthetic bundles. Warehouse quorum uses integer configuration
  checks, boolean rival checks, slash-qualified external components, 43-record populations,
  scoped policy and separate logs/configuration/repository/history files. Unfamiliar cache
  uses alert-shaped JSON, logs and configuration with absent executor/control evidence.
- Added sample/schema consistency, read-only-source and separate-case regression checks.
- Refreshed the existing four-page design source/PDF and visually inspected all four pages.
- Prepared current measured usage, demonstration instructions, actual accepted reports
  and immutable exports in a new local package. The earlier package remains preserved.

Native/portable runtime Python source, migrations and frontend match the baseline.
Successful T01/T02 contracts, causal/rival checks and confidence thresholds retain their
baseline source. Stage C's conditional Import Incident workspace was not entered.

## 3. Qualification and security

The 46 focused portable/schema/sample tests pass. This includes the existing nine
inventory/two-population cases, missing and contradictory evidence, bad references,
future data, digest tampering, injected text, secret masking, traversal, remote paths,
symlinks, hardlinks, special files and size/encoding limits. Five additional regression
cases exercise the new sample assets, schema drift and separate-case evidence identity.

Two targeted real PostgreSQL 18 tests pass against disposable infrastructure. They
verify read-only portable HTTP projections, append-only persistence, original-report
idempotency, native export preservation and the shared native/portable runner lock.
The deployed database receives no new sample persistence in this session.

Ruff, strict mypy, frontend TypeScript, API contract drift and secret scanning pass.
The PDF has exactly four rendered pages. Public samples run through the normal local
CLI with immutable original bytes. Warehouse quorum selects the existing narrow bound
precondition at 100/100 using six snapshot operations. Unfamiliar cache selects the
generic inventory and abstains using four operations. Both use zero provider calls.
Their exported JSON contains the same trace copied to separate trace artifacts.

These are single-developer deterministic measurements. External AI generation,
iterative imported model-tool collection and imported-AI isolation are unimplemented
and unqualified. Independent reviews and hidden-case results remain unexecuted.
Final exact-commit GitHub CI supplies the comprehensive release regression result.
The exact final commit and CI result accompany the final owner handover and the local
package's `release-identity.json`.

## 4. Retained investigations and measured usage

All 38 historical native export digests match the pre-session capture. Accepted T01
and T02 report, readable report, trace and JSON export bytes match their captured values.
Both evidence snapshot digests match. The continuation retains PAUSED and the untracked
gap proposal retains its original SHA-256.

| Case | Investigation | Selected result |
| --- | --- | --- |
| T01 | `8e91a12e-0989-4966-a939-47800d20dad2` | 100/100 at `normalize_transform`, original abstention retained |
| T02 | `1b519247-2f11-491f-ad73-dcca26f87d08` | 100/100 at `source_api`, source-contract mismatch |

This preparation session issued zero live provider requests and added zero native tool
calls. Historical totals remain 101 provider request reservations and 234 native tool
calls, with zero protected-demo uses. Three protected demo requests remain reserved.
Current owner-CLI Groq capacity reads 80 available outside that reserve. This ledger
reading does not grant live execution authority. No live qualification was proposed or
executed. A future live run requires an exact provider/profile/quota/token/request plan
and explicit owner approval. [Measured usage and unknowns](LEVEL1_USAGE.md)

## 5. Submission handover

| Deliverable | Verified path |
| --- | --- |
| Source and setup | `README.md`, repository `dharaksh2807-svg/custodian` on `main` |
| Four-page design | `docs/LEVEL1_DESIGN.md`, `output/pdf/LEVEL1_DESIGN.pdf` |
| Format and schema | `docs/PORTABLE_EVIDENCE.md`, `docs/schemas/` |
| Usage | `docs/LEVEL1_USAGE.md`, `.local/submission-phase09b/usage-declaration.json` |
| Demonstration and decisions | `docs/LEVEL1_SUBMISSION.md` |
| Accepted JSON/readable/trace exports | `.local/submission-phase09b/t01/`, `.local/submission-phase09b/t02/` |
| Synthetic example reports and traces | `.local/submission-phase09b/portable/` |
| Package identity and hashes | `.local/submission-phase09b/release-identity.json`, `artifact-manifest.json` |
| Qualification evidence | `.local/phase09b/`, baseline Phase 09 exact-commit CI |
| Historical artifacts and licenses | Preserved `.local/submission/` and existing phase tags |

The new local package is ignored by Git and remains on the owner's machine. Retained
exports include operational scope identifiers. Owner review precedes external sharing.
Source visibility remains PUBLIC. New release commit metadata uses the owner's GitHub
no-reply address. The baseline commit, historical records and tags remain preserved.

## 6. Outstanding acceptance and potential blockers

- External provider-backed bundle investigation remains a technical gap. If organizer
  evaluation requires that path, this release does not satisfy that requirement.
- Nine inventory labels and narrow precondition demonstrations do not establish broad
  nine-class AI coverage, arbitrary program understanding or hidden-incident performance.
- Member 2 usability/security and clean-install review, Member 3 independent causal/blind
  grading and a genuinely separate-machine installation remain pending.
- Organizer confirmation of bundle interoperability, Level 1 package requirements,
  schedule, team/IP terms and judge repository access remains pending.
- The owner retains submission suitability, licensing, external sharing/access and final
  submission decisions. Historical Git identifiers remain a privacy review item.
- Groq's revised output ceiling has offline qualification. Any new genuine qualification
  requires a bounded owner decision and fresh admission. Protected demos stay reserved.

Technical preparation is complete for the format-limited implementation. Formal
acceptance and overall submission readiness remain PARTIAL. No teammate sign-off,
organizer confirmation, hidden-test acceptance or external submission is claimed.
