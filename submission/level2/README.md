# Custodian Level 2 submission

## Judge walkthrough

1. Read the [four-page design](../../output/pdf/LEVEL2_DESIGN.pdf), [evaluation summary](../../docs/LEVEL2_EVALUATION.md) and [usage declaration](../../docs/LEVEL2_USAGE.md).
2. Open the [deployed dashboard](https://custodian-production-aa92298d.up.railway.app). Runtime 653964a is the validated application. The full native package view requires the owner's shared operator capability. Public samples can be discovered without that credential. Custom validation requires the dedicated import capability.
3. Inspect the credential-free [native package and actual human send-back](../evidence/level2-release/approval-package.md). Follow the source-bound RCA, conditional recommendation, affected populations, ten risk dimensions, nine validation steps and rollback uncertainty. Compare its [JSON](../evidence/level2-release/approval-package.json) and [original sanitized trace](../evidence/level2-release/trace.json).
4. Inspect the genuine [imported producer correction](imported/approval-package.md), [JSON package](imported/approval-package.json), [trace](imported/trace.json), [model/translation provenance](imported/provenance.json) and [usage](imported/usage.json). It corrects actual concurrent_streams from 16 toward the required at_most 8 ceiling, preserving the requirement.
5. Read the separate original [imported actual human decision](imported/human-decision.json). The archived package export predates this decision and retains its original empty decision list. The later actual human conditionally approves with unresolved prerequisites. Imported session expiry prevents a fresh session-authorized re-export. Both archived records retain their original contents.
6. View the existing [recorded deployed workflow](../evidence/level2-release/retained-genuine-workflow.webm). It inspects copied genuine history and performs zero new investigations. The presentation and video remain separate deliverables.

The native actual human requests further investigation. Every proposal, package and decision remains not_applied. Approval never triggers remediation. Shared credentials establish capability possession and provide no individual-engineer identity assurance.

## Current limitations

Fresh generation is unavailable at the final qualification checkpoint. Native automatic investigations remain paused. Concurrent filtering, duplication and mapping remain unqualified. Conditional remediation still requires business-policy confirmation, complete source, event-level reconciliation and recoverable rollback evidence where applicable. Blinded failures and semantic recommendation failures remain in the evaluation summary. The public artifacts contain selected synthetic cases and establish no general reliability rate.

## Final owner checklist

- [ ] Review the four-page design PDF and artifact index against the organizer's exact Level 2 form.
- [ ] Confirm the final repository commit and public artifact links in the portal fields.
- [ ] Supply the separate presentation and video deliverables. This preparation does not modify either.
- [ ] Review public synthetic evidence and licensing/third-party notices for submission suitability.
- [ ] Share an appropriate import-only capability privately if judges need custom validation. Share operator authority only with authorized reviewers.
- [ ] Use the recorded fallback while fresh provider generation remains unavailable. No fresh-generation success should be promised.
- [ ] Retain the conditional human-review prerequisites and not_applied boundary in the submission narrative.
- [ ] Submit through the hackathon portal as the owner.

[Release, rollback and deployed verification](../../docs/LEVEL2_FINAL_DEPLOYMENT_REPORT.md) records runtime 653964a, evidence baseline 80a031f and the protected rollback checkpoint. All historical evidence remains available through its original paths.
