# Phase 09 targeted remediation

23 December 2026. Corrections to the Level 1 baseline
`8b7c6121bb8a8a50be9f2179ff19a595a4c2b839` on `main`.
Baseline exact-commit CI `51256123979` passed seven jobs. The checkout had only the
untracked gap proposal. A local editor lock covered this single-editor session.

## Findings and resolutions

| Finding | Resolution |
| --- | --- |
| Diagnostic export digest ordering | Sanitize the complete diagnostic first, then hash its persisted translated draft and provenance body. Existing export validation and append-only audit checks remain enforced. A baseline-image replay reproduced `diagnostic_translation_integrity`. The corrected newly recorded diagnostic exports successfully. |
| Credential and PII projection gaps | Share sensitive-key recognition across structured masking and text redaction. Cover JSON and escaped JSON, nested log JSON, provider-prefixed and camel-case keys, DSNs, cookies, personal email fields, PostgreSQL URI aliases and complete Basic/Bearer authorization values. Preserve input/output token counters and non-sensitive summaries. Remove overlapping escaped-value matches after a malformed-input check reproduced excessive backtracking, and enforce a timeout-bounded regression. |
| Conditional Linux owner/API UID collision | Reserve UID/GID 65532 for the API image and Compose service. Deny that UID at owner authorization and offline enrollment. Bootstrap and additive upgrades share immutable enrollment checks. Setup rejects a reserved owner UID. Keep simulator UID 1000 and existing state-volume ownership. |
| Unaccounted Groq/xAI standalone smoke traffic | Disable both standalone scripts and adapter smoke methods. Scripts return a blocked result with zero requests and exit 2. Adapter methods raise before HTTP dispatch. Direct users to quota registration and the accounted owner CLI `verify-model` and `run` workflow, subject to the existing authorization gates. |
| Groq rolling TPM omitted completions | Include measured total usage or conservative input/output reservations in the combined TPM window. Include output reservations in admission. Clip each new Groq generation's output ceiling to its remaining per-request TPM space and send that exact durable limit. Oversized input fails without a retry wait. Existing daily, TPD, request and protected-demo checks stay enforced. |
| Public documentation privacy and stale visibility | Replace personal email addresses, absolute home paths and known real provider project identifiers with portable paths and stable owner-local aliases. Current visibility descriptions record the observed PUBLIC repository. Retain historical phase evidence and technical identifiers needed to reproduce investigations. |
| Remaining UI/security review findings | Compare recorded Phase 06 findings with the integrated dashboard. Provenance, confidence explanation, immutable verification history and readable provider failures are present. Extend injection heuristics for demonstrated disregard/forget and chat role-marker variants, with benign negative controls. |

Groq documents a combined input/output TPM limit. Separate organization-specific input
and output limits may also apply. This correction implements the existing configured
combined cap and conservatively retains cached input in local accounting.
[Groq rate-limit documentation](https://console.groq.com/docs/rate-limits)

## Measured verification

- 94 focused backend unit/security tests passed in 0.44 seconds. All provider transports
  in these tests are deterministic. Coverage includes masking at the tool/provider
  projection, structured logger, diagnostic persistence and quota-result boundaries.
- 16 focused PostgreSQL 18 tests passed in 28.11 seconds against disposable infrastructure.
  These cover diagnostic persistence/exports, both migration enrollment paths, provider
  isolation/fallback policy, measured and unknown Groq usage, clipping and the ordinary
  investigation loop sending the persisted output ceiling. Provider results are mocks.
  All four diagnostic persistence cases passed a final masking recheck in 11.86 seconds.
- Ruff passed. Strict mypy passed for 55 source files. Frontend TypeScript and OpenAPI
  contract checks passed. Secret scanning and `git diff --check` passed.
- Docker Compose configuration and the final multi-stage API image build passed.
  The actual API process runs as UID 65532, rejects owner operations and cannot switch
  to UID 1000. The actual enrolled owner CLI successfully reads its quota ledger.
  UID 1000 retains write permission on the existing simulator state volume.
- Both disabled standalone scripts return `BLOCKED`, exit 2 and report zero requests.
  Final exact-commit GitHub CI supplies comprehensive regression validation.

## Retained evidence and budget

All 38 historical investigation export digests match their pre-edit values. Both accepted
reports, exports, traces and readable reports match byte-for-byte across the API rebuild.
Both retained evidence snapshot digests also match.

| Case | Investigation | Retained result |
| --- | --- | --- |
| T01 | `8e91a12e-0989-4966-a939-47800d20dad2` | Selected host assessment at 100/100, `normalize_transform` |
| T02 | `1b519247-2f11-491f-ad73-dcca26f87d08` | Diagnosed at 100/100, `source_api` contract mismatch |

The ledger contains 101 provider requests before and after remediation, with zero
protected-demo requests used. This session issued zero live provider requests.
Three protected demo reserves remain available. The continuation retains `PAUSED`.
The gap proposal retains its original SHA-256 and stays untracked. Source access remains
limited to curated reader views. Successful reasoning, reference contracts, confidence
thresholds and causal/rival validation retain their baseline source.

Machine-readable local verification artifacts are under `.local/phase09-remediation`.
They include before/after export hashes, endpoint snapshots, build/static/test logs and
actual container identity checks.

## Deferred qualification and privacy exposure

Independent Member 2 usability/security and clean-install evaluation, Member 3 causal
and blind-case grading, the required second-machine installation, organizer confirmations
and owner submission decisions remain open. Formal phase acceptance remains PARTIAL.

The Groq output ceiling correction has offline qualification. Genuine generation with
that revised ceiling remains unexecuted under this session's zero-live-call boundary.
Injection flags remain heuristic and do not establish comprehensive detection.

Earlier commits and tags still contain personal contact information, absolute local
paths and provider project identifiers. Existing Git author metadata also contains a
personal email. Current tracked Markdown scans found zero remaining personal email,
absolute home-path or known provider-identifier matches. The repository's existing
history remains available publicly. The release uses the owner's GitHub no-reply email
for its new commit metadata. Repository visibility remains PUBLIC.
