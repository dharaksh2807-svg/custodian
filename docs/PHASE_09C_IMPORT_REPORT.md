# Phase 09C external incident import

The Import Incident workspace is immediately below Incidents. It supports drag/drop,
file browsing, paste, complete sample envelopes, generated schemas, preview, validation,
progress, deterministic investigation and imported history. Results expose cause,
affected component, confidence gates, claims, provenance, hypotheses, impact, missing
evidence, contradictions and trace, with JSON/readable/trace downloads.

The API transports the existing multi-file manifest and exact evidence strings in
`custodian-import-1`. It calls the existing portable engine and append-only persistence.
No separate diagnosis engine was added. A dedicated import-only capability authorizes
execution, with same-origin browser checks. It grants no OS-owner or provider authority.
The local capability was provisioned in ignored mode-0600 files during qualification.

Limits include 7 MiB transport, ten evidence files, 64 KiB per file, 1 MiB decoded
content, bounded nesting, ten-second upload and cooperative execution deadlines,
private temporary directories and deterministic cleanup. Safe relative paths, exact
manifest file sets, original hashes and existing typed bindings are required. Shared
runner locking prevents native/portable overlap. Reports are masked before metadata
persistence. Original bytes are temporarily staged privately for hash verification.

Qualification passed 90 focused unit/security tests and targeted PostgreSQL checks for
portable append-only persistence, exports and runner locking. Actual Chromium testing
covered capability rejection, sample/paste execution, multi-file browsing, malformed JSON,
validation-only preview, warehouse diagnosis, cache abstention, trace download and
1440-pixel desktop / 390-pixel mobile rendering without horizontal overflow.
Screenshots are under `.local/phase09c/`. Final CI supplies comprehensive regression checks.

All 38 native investigation export hashes and accepted T01/T02 evidence are preserved.
Provider request totals remain 101 with zero new live provider requests and zero protected
demo uses. The three demo reserves, PAUSED continuation and untracked gap proposal remain
preserved. Browser tests append synthetic portable assessments only, without changing
native investigation history.

Supported upload formats are complete import JSON envelopes or a manifest with supported
UTF-8 `.json`, `.txt`, `.log` and `.md` evidence files. Flat browsing uses base names.
Nested paths require an envelope. Unsupported schemas and missing files fail closed.
The existing verifier qualifies only instrumented bound-precondition failures. Its
confidence remains an uncalibrated heuristic. External AI integration, arbitrary schemas,
customer database connectivity and Level 2 remain outside this release. Independent
human/second-machine and organizer acceptance remain pending.
