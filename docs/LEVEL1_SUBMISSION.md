# Level 1 technical submission preparation

23 December 2026. Technical preparation is complete for the bounded release described
in the Phase 09B handover. Formal acceptance remains PARTIAL.

## Artifacts

| Artifact | Repository or local path |
| --- | --- |
| Source and one-command setup | `README.md` in `dharaksh2807-svg/custodian`, branch `main` |
| Four-page design | `docs/LEVEL1_DESIGN.md` and `output/pdf/LEVEL1_DESIGN.pdf` |
| Current decision and limitations | `docs/PHASE_09B_RELEASE_HANDOVER.md` |
| Supported format and exact schemas | `docs/PORTABLE_EVIDENCE.md` and `docs/schemas/` |
| Public synthetic examples | `examples/portable/precondition`, `warehouse-quorum`, `unfamiliar-cache` |
| Measured usage | `docs/LEVEL1_USAGE.md` and `.local/submission-phase09b/usage-declaration.json` |
| Retained accepted evidence | `.local/submission-phase09b/t01` and `t02`, each with export, report, readable report and trace |
| Synthetic example reports | `.local/submission-phase09b/portable/` |
| Independent evaluation instructions | `docs/LEVEL1_EVALUATION.md` and `docs/PHASE_08_INDEPENDENT_EVALUATION_HANDOVER.md` |
| Attribution | `docs/THIRD_PARTY_NOTICES.md` and the preserved `.local/submission/third-party-licenses/` |

The new local package has a SHA-256 artifact manifest and release identity. The previous
`.local/submission` package retains its historical content. Local packages contain
operational scope identifiers and require owner review before sharing. Existing source
visibility is PUBLIC. License selection, access changes and external submission remain
owner decisions. [Current technical handover](PHASE_09B_RELEASE_HANDOVER.md)

## Demonstration sequence

1. Run `python3 scripts/setup_local.py`. Open the local dashboard and show source health,
   three actual complete windows, role separation and the read-only investigation boundary.
2. Open retained T01 using `http://127.0.0.1:8000/?investigation=8e91a12e-0989-4966-a939-47800d20dad2`.
   Explain the separate 100/100 selected host assessment and original terminal abstention.
3. Open retained T02 using `http://127.0.0.1:8000/?investigation=1b519247-2f11-491f-ad73-dcca26f87d08`.
   Show the host-selected source-contract cause, eight tools and one genuine Groq
   synthesis generation. Explain captured historical time and synthetic source provenance.
4. Expand claims, causal ordering, negative controls, rivals, confidence contributions
   and evidence. Export JSON, readable report and trace. Earlier 503 and rejected attempts
   stay visible as separate history.
5. Run the warehouse example locally.

   ```sh
   backend/.venv/bin/python -m custodian.portable \
     --root examples/portable/warehouse-quorum --manifest bundle.json --investigate
   ```

   Its synthetic deterministic assessment identifies a bound quorum precondition failure.
   Logs, configuration, repository and history files remain untrusted contextual snapshots.
6. Change `--root` to `examples/portable/unfamiliar-cache`. Show generic inventory selection,
   missing executor/control evidence and an inconclusive result. Both examples use zero
   provider requests. Existing `--persist` can append a masked portable result to metadata
   for the dashboard's Portable snapshots tab. Use the README's read-only container mount
   command when the backend environment is not installed on the host.
7. State the release limit clearly. Provider-backed investigation supports native LogiFlow
   evidence. Imported portable snapshots use deterministic verification. External AI
   integration received a Phase 09B feasibility NO-GO. Broad nine-class and hidden-bundle
   accuracy remain unqualified.
8. End with the pending human/organizer decisions and technical evidence inventory.

A retained export is an offline replay with its original timestamp. It never counts as
a fresh provider execution. The demonstration above requests zero live provider calls.
The original continuation remains PAUSED and three protected demo requests remain reserved.

## Models, configuration and services

Retained T01 uses Gemini `gemini-helium`, prompt `investigation-v13`, with six tools and
three accounted operations including a failed attempt. Retained T02 uses Groq
`openai/gpt-oss-120b`, prompt `investigation-v21` and diagnostic references v5. Its genuine
record uses eight tools and one generation. Per-job configuration, prompt, policy,
cutoff and evidence hashes are exported with each investigation. Historical records
retain their captured contracts. Provider outputs are not bit-for-bit reproducible.

The backend has Gemini, Groq and xAI adapters. Genuine xAI generation remains unqualified
and paid authorization remains disabled. Groq's revised completion-token ceiling has
offline qualification. The portable engine uses zero provider operations. Runtime
services are local PostgreSQL/Compose, LogiFlow, FastAPI and the compiled React SPA.
GitHub supplies source and CI. Dependencies come from their public registries.
[Measured usage declaration](LEVEL1_USAGE.md)

## Outstanding decisions

- Member 2 must perform independent usability/security and clean-install evaluation.
- Member 3 must perform independent causal and blind-case grading. A genuinely separate
  machine must complete the required installation check.
- The owner must obtain organizer confirmation of the incident format, Level 1 package
  scope, evaluation timeline, team/IP conditions and repository/judge access requirements.
- The owner must decide whether the current format-limited implementation is suitable
  for submission, especially if judges require provider-backed external-bundle execution.
- The owner must review reports, operational identifiers, dependency licensing, final
  commit and all seven exact-commit CI jobs before making the external submission.

Formal acceptance remains PARTIAL. The external provider-backed bundle path remains a
technical capability gap. Its release treatment depends on organizer expectations and
the owner's submission decision. Level 2 remains outside this release.

## Phase 09C demonstration addition

Open the Import Incident workspace. Provision the dedicated capability using the current
portable guide. Load the warehouse sample, validate its five evidence files, and run
Validate & Investigate. Show the deterministic mode, selected bound configuration
precondition, 100/100 host evidence strength, claim operands and trace. Download JSON,
readable and trace results. Load unfamiliar cache and show honest abstention. Repeat by
browsing `bundle.json` plus evidence files, or pasting the complete downloaded envelope.
Imported history preserves both outcomes. This dashboard path is independent of external
AI integration. All these steps issue zero provider requests.
