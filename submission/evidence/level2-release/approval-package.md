# CUSTODIAN engineering approval package

Package `46c06773-3040-4996-9539-059b0e86ebf9` · revision 1
Package SHA-256 `334c44430f7a8db45c34ffaaa311b1ed01388793449fb3f74c7e6b2add7d0c55`

Engineering readiness **conditional**
Effective review **further\_investigation\_requested**
Current package **True** · status **not_applied**

Human review requires resolution of the listed policy, source, current-state and recovery prerequisites.

## Incident and selected RCA

tracking\_mart completeness\_ratio degradation
Selected outcome diagnosed. Original investigation state diagnosed.
Components normalize\_transform, tracking\_mart
Abnormal signal \{'baseline': 1, 'observed': 0.666666666666667, 'severity': 'medium', 'threshold': 4, 'window\_end': '2026-12-22T16:06:30\+00:00', 'metric\_name': 'completeness\_ratio', 'reason\_code': 'persistent', 'component\_id': 'tracking\_mart', 'window\_start': '2026-12-22T16:06:00\+00:00', 'classification': 'real\_incident'\}
Selected RCA \{'claim\_ids': \['306551d9-6f1a-401c-98ae-77c1aa53e6f1', 'e7b60a99-b3c2-49fe-8aee-1487cd16d453', '4726aeac-7e76-491b-9277-0e8d1ea61f9a', 'c623ff35-6ae3-49ff-87d5-8c3e3f49fb11', '36d21491-d193-439c-9d69-16a6c0baa9dd', 'ba829454-3566-462f-84dc-c09ad83acb20', '2f2f0c94-a6a9-431b-860f-416f4ee3edc4'\], 'statement': 'normalize\_transform has observed support for filtering. Causal explanation is inferred.', 'component\_id': 'normalize\_transform', 'mechanism\_code': 'filtering'\}
Confidence score 100, kind heuristic, band high.
Host-qualified evidence-strength heuristic. Statistical calibration is unestablished.

## Evidence-grounded summary

- **evidence\_supported** Selected host verification outcome is diagnosed. Evidence native:change:181244bcc0d1ae72bcf230d0a67d3246808d320d34d1444628fb3232776614c6, native:count:43ffb1c8d78a1e53063ffe641a852b922a847d238423813bc04afcd5d28a64f4, native:count:51ace5d3ef7d86b4fe02556f1d190930b7cc86bb1dfd0453bae75becad7b68c3, native:count:8a2061971b06e7701311a22f9581f325af504ebd52935eac654059a0e23118c0, native:edge:08a3c941e9fc5e68c17a10ae4c2d2e4f8070460a63128e073dfa97eeed9de68f, native:edge:8d1a02b361d959de07b1cc281d619e34bafc98b4bf3abc02efe380da3b42a2eb, native:edge:e84bfde238d179b79d30f50faeaf9e64285072ddfcdbe7255e047235321240c5, native:metric:48555b6b24a8a619a573ba5f2e18733fd39d3490d446fe0f9f45bf8cb224e9a7, native:metric:bb24cb14d24946ba8d6734414255aa0476ccae4fbe48a03bccb9beda787ac24a, native:metric:efb58b7a49ef3170651241d73771c56ff61aabac191a2d88c22f3b2baccefb73, native:quality:3ffdfa599144f541f0dbb3657ffb6722037c7f2968e02c3a5631f0e282f79a09, native:quality:4bfa5ea052359d240c1cacdb56ec927ebee1dca5367197f97f8cd96ee9f2e133, native:quality:a8edf4e9d973bb7477000a678043a7ca35b2b0c5de3e5f23e84565f1332af2d6
- **host\_calculation** Population 41c7854a-8ce3-55c7-af53-1814429cad53 has 90 accepted inputs and 60 distinct\_emitted outputs, with shortfall 30. This population remains separate from all other windows and stages. Evidence native:count:51ace5d3ef7d86b4fe02556f1d190930b7cc86bb1dfd0453bae75becad7b68c3
- **host\_calculation** Population 4bfcb26b-a869-5726-ae35-a039c1f9b08b has 90 accepted inputs and 90 distinct\_emitted outputs, with shortfall 0. This population remains separate from all other windows and stages. Evidence native:count:43ffb1c8d78a1e53063ffe641a852b922a847d238423813bc04afcd5d28a64f4
- **host\_calculation** Population d60f7588-db8a-5e81-aa2b-d9d7a2b7d696 has 90 accepted inputs and 60 distinct\_emitted outputs, with shortfall 30. This population remains separate from all other windows and stages. Evidence native:count:8a2061971b06e7701311a22f9581f325af504ebd52935eac654059a0e23118c0, native:operational:observed\_populations/0
- **host\_calculation** Counts and ratios are per captured population. Stages and windows are never summed. An input/output gap does not identify event membership or recoverable records. Accepted inputs can include previously emitted or duplicate records. Native output arithmetic uses captured distinct emitted event counts, never an unlabelled downstream count that may have shipment grain. Evidence native:count:51ace5d3ef7d86b4fe02556f1d190930b7cc86bb1dfd0453bae75becad7b68c3, native:count:43ffb1c8d78a1e53063ffe641a852b922a847d238423813bc04afcd5d28a64f4, native:count:8a2061971b06e7701311a22f9581f325af504ebd52935eac654059a0e23118c0, native:operational:observed\_populations/0
- **evidence\_supported** Reachability uses captured dated edges at observed boundaries only. Missing edges and current topology remain unknown. Reachability does not establish actual impact. Evidence native:edge:e84bfde238d179b79d30f50faeaf9e64285072ddfcdbe7255e047235321240c5
- **missing\_evidence** Some count records lack a component or window. Preserve their run identities without inventing stage or time bindings. Evidence
- **observed** Captured change fragment for normalize\_transform. WHERE r.payload-&gt;&gt;'status' &lt;&gt; 'delivered' Evidence native:change:181244bcc0d1ae72bcf230d0a67d3246808d320d34d1444628fb3232776614c6
- **conditional\_advice** Closing the observed count shortfall is a conditional scenario. No recovered record count or future completeness is verified. Evidence native:count:51ace5d3ef7d86b4fe02556f1d190930b7cc86bb1dfd0453bae75becad7b68c3, native:count:43ffb1c8d78a1e53063ffe641a852b922a847d238423813bc04afcd5d28a64f4, native:count:8a2061971b06e7701311a22f9581f325af504ebd52935eac654059a0e23118c0, native:operational:observed\_populations/0
- **evidence\_supported** Zero observed quality violations describe only the captured rules and populations. They establish neither future quality nor coverage of newly admitted records. Evidence native:quality:3ffdfa599144f541f0dbb3657ffb6722037c7f2968e02c3a5631f0e282f79a09, native:quality:4bfa5ea052359d240c1cacdb56ec927ebee1dca5367197f97f8cd96ee9f2e133, native:quality:a8edf4e9d973bb7477000a678043a7ca35b2b0c5de3e5f23e84565f1332af2d6

## Observed populations

| Population | Component | Input basis | Inputs | Output basis | Outputs | Shortfall | Output/input |
|---|---|---|---|---|---|---|---|
| 41c7854a-8ce3-55c7-af53-1814429cad53 | None | accepted | 90 | distinct_emitted | 60 | 30 | 66.67% |
| 4bfcb26b-a869-5726-ae35-a039c1f9b08b | None | accepted | 90 | distinct_emitted | 90 | 0 | 100.00% |
| d60f7588-db8a-5e81-aa2b-d9d7a2b7d696 | normalize\_transform | accepted | 90 | distinct_emitted | 60 | 30 | 66.67% |
Observed completeness\_ratio at tracking\_mart. current 66.67%, baseline 100.00%, deviation -33.33 percentage points. Current population 41c7854a-8ce3-55c7-af53-1814429cad53, comparison 4bfcb26b-a869-5726-ae35-a039c1f9b08b.
Observed completeness\_ratio at tracking\_mart. current 66.67%, baseline 100.00%, deviation -33.33 percentage points. Current population d60f7588-db8a-5e81-aa2b-d9d7a2b7d696, comparison 4bfcb26b-a869-5726-ae35-a039c1f9b08b.

Populations remain separate. Count gaps leave event eligibility and recoverability unresolved.

## Conditional improvement and change reach

- Population 41c7854a-8ce3-55c7-af53-1814429cad53. Conditional additional outputs 30. Assumptions Business policy confirms these inputs should produce outputs. The intervention removes the complete cause without bypassing valid guards. The affected population is bound to the proposed intervention target. Source records remain available and replay is safe and idempotent. Matched event identities establish eligibility and exclude already emitted records.
- Population d60f7588-db8a-5e81-aa2b-d9d7a2b7d696. Conditional additional outputs 30. Assumptions Business policy confirms these inputs should produce outputs. The intervention removes the complete cause without bypassing valid guards. The affected population is bound to the proposed intervention target. Source records remain available and replay is safe and idempotent. Matched event identities establish eligibility and exclude already emitted records.
- Potential reach at 2026-12-22T16:05:00Z. normalize\_transform → tracking\_mart. Evidence native:edge:e84bfde238d179b79d30f50faeaf9e64285072ddfcdbe7255e047235321240c5
- Potential reach at 2026-12-22T16:05:30Z. normalize\_transform → tracking\_mart. Evidence native:edge:e84bfde238d179b79d30f50faeaf9e64285072ddfcdbe7255e047235321240c5
- Potential reach at 2026-12-22T16:06:00\+00:00. normalize\_transform → tracking\_mart. Evidence native:edge:e84bfde238d179b79d30f50faeaf9e64285072ddfcdbe7255e047235321240c5
- Potential reach at 2026-12-22T16:06:00Z. normalize\_transform → tracking\_mart. Evidence native:edge:e84bfde238d179b79d30f50faeaf9e64285072ddfcdbe7255e047235321240c5

## Proposed intervention

**Model-proposed advice** Review the full source of \`component:normalize\_transform\` \(target \`I1\`\) and revert or correct the offending filter predicate \`WHERE r.payload-&gt;&gt;'status' &lt;&gt; 'delivered'\` introduced in version \`v2\` \(R1\) back to the previous contract behavior \(\`WHERE TRUE\`\), while preserving any unrelated predicates, validation, and permission guards. Because full source text is not available in the capture, inspect the full definition before implementing any change.

Model rationale The captured change in R1 is the only documented modification coinciding with the transition from 90 emitted rows \(R2\) to 60 emitted rows with 30 filtered \(R3, R4\). Reverting or correcting this specific predicate at the producer \`normalize\_transform\` directly addresses the inferred filtering mechanism without altering the downstream contract at \`tracking\_mart\`.

- Target normalize\_transform · captured version 78d9ceb806f4a520a373e39c3831ef5cdb2d6ba2fbad88dda4b1d90816ea374f

## Risks and prerequisites

- **compatibility** A target change can alter a downstream consumer's assumptions. Consequence Dependent outputs may become incompatible or inconsistent. Prerequisite Review the reachable consumer contracts against the exact proposed change. Severity unknown. Likelihood unknown.
- **disruption** Changing the target may interrupt processing during transition. Consequence In-flight windows may fail or remain partially processed. Prerequisite Identify the change boundary and verify handling of in-flight work before implementation. Severity unknown. Likelihood unknown.
- **irreversibility** Reverting code or configuration does not undo emitted data or side effects. Consequence Previously emitted records may require a separate restoration plan. Prerequisite Identify a recoverable preimage and data restoration prerequisites before any change. Severity unknown. Likelihood unknown.
- **data\_loss** Changing row selection or transformation can omit eligible records. Consequence Valid records may remain missing or be discarded. Prerequisite Compare eligible event identities and preserve all unrelated guards. Severity unknown. Likelihood unknown.
- **unintended\_inclusion** Relaxing selection may admit records outside business policy. Consequence Invalid or unauthorized populations may enter downstream data. Prerequisite Confirm business eligibility and the complete source before relaxing selection. Severity unknown. Likelihood unknown.
- **duplicates** Changed selection or reprocessing may emit an existing event again. Consequence Downstream aggregates may double count records. Prerequisite Prove event-key uniqueness and idempotency with matched input/output samples. Severity unknown. Likelihood unknown.
- **contract** Newly emitted or modified records may violate a consumer contract. Consequence Consumers may reject records or silently misinterpret fields. Prerequisite Check required fields, types and consumer compatibility on the proposed population. Severity unknown. Likelihood unknown.
- **ordering** Late or newly admitted events may violate event ordering. Consequence Sequence-dependent consumers may compute inconsistent state. Prerequisite Compare event and processing order for matched keys, including late-arrival cases. Severity unknown. Likelihood unknown.
- **security** Changing access boundaries can broaden the authorized data or actor scope. Consequence An unintended principal may gain access or an authorized reader may lose it. Prerequisite Review least-privilege grants and positive/negative authorization checks for each principal. Severity unknown. Likelihood unknown.
- **resources** Additional output or changed capacity settings may increase resource use. Consequence Processing, memory or storage headroom may be exhausted. Prerequisite Measure the matched-window volume and available headroom before choosing an operating limit. Severity unknown. Likelihood unknown.
- **unverified\_assumption** The previous behavior \(\`WHERE TRUE\`\) reflects the intended required contract for \`normalize\_transform\`.
- **unverified\_assumption** No unrelated predicates or permission guards in \`normalize\_transform\` need to be altered alongside this filter condition.
- **missing\_evidence** Full unredacted source code of \`normalize\_transform\` \(only a sanitized diff is available in R1\).
- **missing\_evidence** Event-level samples verifying which specific records were excluded by the predicate.
- **missing\_evidence** Business policy confirming whether \`'delivered'\` status records are required downstream.
- **missing\_evidence** Authoritative business eligibility for the proposed population is unestablished. A count ratio or output minimum does not establish which records should be included.
- **missing\_evidence** Captured observations do not establish the current deployed state or artifact recoverability.
- **missing\_evidence** The complete source/query and exact editable source file are unavailable for at least one target. A captured diff is not a complete query.

## Validation plan

### preconditions · pre_change

Observable Business eligibility and exact target preimage. Population Proposed intervention targets and newly admitted event identities.
Baseline None. Current None.
Acceptance Responsible engineer confirms authoritative eligibility policy, complete source and recoverable pre-change artifact with a matched event sample.
Threshold basis engineering_suggestion. Executability requires_information. Result not_executed.
Failure Policy, source, event eligibility or recoverability is unresolved.
Prerequisites Obtain the policy and complete source from the responsible owner.
Evidence

### metric-1 · post_change

Observable completeness\_ratio. Population Current run 41c7854a-8ce3-55c7-af53-1814429cad53, 2026-12-22T16:05:30Z to 2026-12-22T16:06:00Z. Comparison run 4bfcb26b-a869-5726-ae35-a039c1f9b08b, 2026-12-22T16:05:00Z to 2026-12-22T16:05:30Z..
Baseline 1.0. Current 0.6666666666666666.
Acceptance For a new matched-duration, policy-eligible population, compare completeness\_ratio against the captured balanced comparison 1.0. This target is conditional on equivalent inputs, denominators and business eligibility.
Threshold basis observed_comparison. Executability requires_new_observation. Result not_executed.
Failure The matched comparison is missed, the denominator changes, or eligibility/quality checks fail.
Prerequisites Confirm comparable population and unchanged metric definition. Confirm authoritative policy before accepting the comparison as a target.
Evidence native:metric:48555b6b24a8a619a573ba5f2e18733fd39d3490d446fe0f9f45bf8cb224e9a7, native:metric:efb58b7a49ef3170651241d73771c56ff61aabac191a2d88c22f3b2baccefb73

### metric-2 · post_change

Observable completeness\_ratio. Population Current run d60f7588-db8a-5e81-aa2b-d9d7a2b7d696, 2026-12-22T16:06:00Z to 2026-12-22T16:06:30Z. Comparison run 4bfcb26b-a869-5726-ae35-a039c1f9b08b, 2026-12-22T16:05:00Z to 2026-12-22T16:05:30Z..
Baseline 1.0. Current 0.6666666666666666.
Acceptance For a new matched-duration, policy-eligible population, compare completeness\_ratio against the captured balanced comparison 1.0. This target is conditional on equivalent inputs, denominators and business eligibility.
Threshold basis observed_comparison. Executability requires_new_observation. Result not_executed.
Failure The matched comparison is missed, the denominator changes, or eligibility/quality checks fail.
Prerequisites Confirm comparable population and unchanged metric definition. Confirm authoritative policy before accepting the comparison as a target.
Evidence native:metric:bb24cb14d24946ba8d6734414255aa0476ccae4fbe48a03bccb9beda787ac24a, native:metric:efb58b7a49ef3170651241d73771c56ff61aabac191a2d88c22f3b2baccefb73

### population-3 · post_change

Observable Matched input/output event reconciliation. Population 41c7854a-8ce3-55c7-af53-1814429cad53.
Baseline None. Current \{'basis': 'accepted', 'input': 90, 'output': 60\}.
Acceptance Account for every eligible input as one unique output or an explicitly policy-authorized rejection. Reconcile event identities within the same stage and window.
Threshold basis engineering_suggestion. Executability requires_new_observation. Result not_executed.
Failure Unexplained missing, duplicate or out-of-policy outputs remain.
Prerequisites Obtain event-level eligibility and stable deduplication keys. Bind missing stage/window information before comparison.
Evidence native:count:51ace5d3ef7d86b4fe02556f1d190930b7cc86bb1dfd0453bae75becad7b68c3

### population-4 · post_change

Observable Matched input/output event reconciliation. Population d60f7588-db8a-5e81-aa2b-d9d7a2b7d696.
Baseline None. Current \{'basis': 'accepted', 'input': 90, 'output': 60\}.
Acceptance Account for every eligible input as one unique output or an explicitly policy-authorized rejection. Reconcile event identities within the same stage and window.
Threshold basis engineering_suggestion. Executability requires_new_observation. Result not_executed.
Failure Unexplained missing, duplicate or out-of-policy outputs remain.
Prerequisites Obtain event-level eligibility and stable deduplication keys. Bind missing stage/window information before comparison.
Evidence native:count:8a2061971b06e7701311a22f9581f325af504ebd52935eac654059a0e23118c0, native:operational:observed\_populations/0

### quality-5 · regression

Observable duplicate violations. Population d60f7588-db8a-5e81-aa2b-d9d7a2b7d696.
Baseline None. Current \{'total': 90, 'violations': 0\}.
Acceptance Repeat this quality rule on a matched eligible population, including newly admitted records. Confirm the owner-approved tolerance. Zero new violations is a suggested safety condition.
Threshold basis engineering_suggestion. Executability requires_new_observation. Result not_executed.
Failure New violations occur, rule coverage changes or the quality sample excludes newly admitted records.
Prerequisites Confirm rule definition and acceptable tolerance.
Evidence native:quality:3ffdfa599144f541f0dbb3657ffb6722037c7f2968e02c3a5631f0e282f79a09

### quality-6 · regression

Observable contract violations. Population d60f7588-db8a-5e81-aa2b-d9d7a2b7d696.
Baseline None. Current \{'total': 90, 'violations': 0\}.
Acceptance Repeat this quality rule on a matched eligible population, including newly admitted records. Confirm the owner-approved tolerance. Zero new violations is a suggested safety condition.
Threshold basis engineering_suggestion. Executability requires_new_observation. Result not_executed.
Failure New violations occur, rule coverage changes or the quality sample excludes newly admitted records.
Prerequisites Confirm rule definition and acceptable tolerance.
Evidence native:quality:4bfa5ea052359d240c1cacdb56ec927ebee1dca5367197f97f8cd96ee9f2e133

### quality-7 · regression

Observable sequence violations. Population d60f7588-db8a-5e81-aa2b-d9d7a2b7d696.
Baseline None. Current \{'total': 30, 'violations': 0\}.
Acceptance Repeat this quality rule on a matched eligible population, including newly admitted records. Confirm the owner-approved tolerance. Zero new violations is a suggested safety condition.
Threshold basis engineering_suggestion. Executability requires_new_observation. Result not_executed.
Failure New violations occur, rule coverage changes or the quality sample excludes newly admitted records.
Prerequisites Confirm rule definition and acceptable tolerance.
Evidence native:quality:a8edf4e9d973bb7477000a678043a7ca35b2b0c5de3e5f23e84565f1332af2d6

### consumer-safety · regression

Observable Consumer contract, duplicate keys and event ordering. Population Changed target and captured reachable consumers, with unaffected control windows.
Baseline None. Current None.
Acceptance Compare schema/type checks, unique event keys, ordering and resource headroom before/after on matched windows. Include newly admitted records and an unaffected control. Set explicit tolerances with the owner before implementation.
Threshold basis engineering_suggestion. Executability requires_information. Result not_executed.
Failure Any agreed tolerance is exceeded or a reachable consumer is unobserved.
Prerequisites Obtain consumer contracts, resource limits and owner-approved tolerances.
Evidence native:edge:e84bfde238d179b79d30f50faeaf9e64285072ddfcdbe7255e047235321240c5

## Rollback assessment

Classification **referenced_recoverability_unverified**

- Artifact 4355f3f7-8f9c-5e87-8113-3b811e9738a7. Digest dfe88090c5ed7ac2f32571f0fc822fda4d8cd281fc7138c7cd6db656f6e2d081. Availability referenced_recoverability_unverified.
- Prerequisite Confirm the exact pre-change contents are available and compatible with current consumers.
- Prerequisite Identify backup/restoration and reconciliation requirements for any emitted or changed data.
- Prerequisite Have the responsible engineer review a restoration procedure before implementation.
- Conditional procedure If the responsible engineer authorizes restoration, restore only the reviewed pre-change artifact using their established procedure.
- Conditional procedure Separately reconcile data emitted during the change. Reverting selection does not remove duplicates or restore lost records.
- Verification Confirm restored artifact identity against the captured or independently recovered preimage.
- Verification Re-run matched-window input/output, contract, duplicate and ordering checks on all affected consumers.
- Residual risk Artifact restoration is untested. Captured identity does not guarantee safe restoration.
- Residual risk Previously emitted data, duplicates, lost records and downstream side effects may be irreversible without additional artifacts.

Rollback trigger Any failed agreed validation, new quality violation or consumer regression requires engineer review of restoration.

## Alternatives

- **model\_proposed** If filtering \`'delivered'\` statuses is actually an intended business requirement, update the downstream contract and expectations for \`completeness\_ratio\` at \`tracking\_mart\` instead of reverting \`normalize\_transform\`.
  - Conditional benefit The proposed benefit remains unverified and requires a matched comparison.
  - Trade-offs May leave the original cause unresolved or shift inconsistency downstream.
  - Prerequisites Confirm business policy, consumer contracts and a recoverable pre-change state.
- **conditional\_advice** Defer the intervention while obtaining missing policy, source and recovery evidence.
  - Conditional benefit Avoids changing populations under unresolved eligibility and restoration assumptions.
  - Trade-offs The observed incident may persist while evidence is obtained.
  - Prerequisites Responsible owner decides whether the observed incident permits deferral.

## Review conditions and unresolved questions

- ` boundary:not_applied ` Endorsement records a review decision. Every package and decision stays not\_applied. Acknowledgment means understood, with resolution still pending.
- ` prerequisite:model_assumption_0 ` The previous behavior \(\`WHERE TRUE\`\) reflects the intended required contract for \`normalize\_transform\`. Acknowledgment means understood, with resolution still pending.
- ` prerequisite:model_assumption_1 ` No unrelated predicates or permission guards in \`normalize\_transform\` need to be altered alongside this filter condition. Acknowledgment means understood, with resolution still pending.
- ` prerequisite:model_missing_0 ` Full unredacted source code of \`normalize\_transform\` \(only a sanitized diff is available in R1\). Acknowledgment means understood, with resolution still pending.
- ` prerequisite:model_missing_1 ` Event-level samples verifying which specific records were excluded by the predicate. Acknowledgment means understood, with resolution still pending.
- ` prerequisite:model_missing_2 ` Business policy confirming whether \`'delivered'\` status records are required downstream. Acknowledgment means understood, with resolution still pending.
- ` prerequisite:business_policy ` Authoritative business eligibility for the proposed population is unestablished. A count ratio or output minimum does not establish which records should be included. Acknowledgment means understood, with resolution still pending.
- ` prerequisite:current_state ` Captured observations do not establish the current deployed state or artifact recoverability. Acknowledgment means understood, with resolution still pending.
- ` prerequisite:complete_source ` The complete source/query and exact editable source file are unavailable for at least one target. A captured diff is not a complete query. Acknowledgment means understood, with resolution still pending.
- ` risk:compatibility ` A target change can alter a downstream consumer's assumptions. Required review. Review the reachable consumer contracts against the exact proposed change. Acknowledgment means understood, with resolution still pending.
- ` risk:disruption ` Changing the target may interrupt processing during transition. Required review. Identify the change boundary and verify handling of in-flight work before implementation. Acknowledgment means understood, with resolution still pending.
- ` risk:irreversibility ` Reverting code or configuration does not undo emitted data or side effects. Required review. Identify a recoverable preimage and data restoration prerequisites before any change. Acknowledgment means understood, with resolution still pending.
- ` risk:data_loss ` Changing row selection or transformation can omit eligible records. Required review. Compare eligible event identities and preserve all unrelated guards. Acknowledgment means understood, with resolution still pending.
- ` risk:unintended_inclusion ` Relaxing selection may admit records outside business policy. Required review. Confirm business eligibility and the complete source before relaxing selection. Acknowledgment means understood, with resolution still pending.
- ` risk:duplicates ` Changed selection or reprocessing may emit an existing event again. Required review. Prove event-key uniqueness and idempotency with matched input/output samples. Acknowledgment means understood, with resolution still pending.
- ` risk:contract ` Newly emitted or modified records may violate a consumer contract. Required review. Check required fields, types and consumer compatibility on the proposed population. Acknowledgment means understood, with resolution still pending.
- ` risk:ordering ` Late or newly admitted events may violate event ordering. Required review. Compare event and processing order for matched keys, including late-arrival cases. Acknowledgment means understood, with resolution still pending.
- ` risk:security ` Changing access boundaries can broaden the authorized data or actor scope. Required review. Review least-privilege grants and positive/negative authorization checks for each principal. Acknowledgment means understood, with resolution still pending.
- ` risk:resources ` Additional output or changed capacity settings may increase resource use. Required review. Measure the matched-window volume and available headroom before choosing an operating limit. Acknowledgment means understood, with resolution still pending.
- ` validation:preconditions ` Future validation is unexecuted. Responsible engineer confirms authoritative eligibility policy, complete source and recoverable pre-change artifact with a matched event sample. Acknowledgment means understood, with resolution still pending.
- ` validation:metric-1 ` Future validation is unexecuted. For a new matched-duration, policy-eligible population, compare completeness\_ratio against the captured balanced comparison 1.0. This target is conditional on equivalent inputs, denominators and business eligibility. Acknowledgment means understood, with resolution still pending.
- ` validation:metric-2 ` Future validation is unexecuted. For a new matched-duration, policy-eligible population, compare completeness\_ratio against the captured balanced comparison 1.0. This target is conditional on equivalent inputs, denominators and business eligibility. Acknowledgment means understood, with resolution still pending.
- ` validation:population-3 ` Future validation is unexecuted. Account for every eligible input as one unique output or an explicitly policy-authorized rejection. Reconcile event identities within the same stage and window. Acknowledgment means understood, with resolution still pending.
- ` validation:population-4 ` Future validation is unexecuted. Account for every eligible input as one unique output or an explicitly policy-authorized rejection. Reconcile event identities within the same stage and window. Acknowledgment means understood, with resolution still pending.
- ` validation:quality-5 ` Future validation is unexecuted. Repeat this quality rule on a matched eligible population, including newly admitted records. Confirm the owner-approved tolerance. Zero new violations is a suggested safety condition. Acknowledgment means understood, with resolution still pending.
- ` validation:quality-6 ` Future validation is unexecuted. Repeat this quality rule on a matched eligible population, including newly admitted records. Confirm the owner-approved tolerance. Zero new violations is a suggested safety condition. Acknowledgment means understood, with resolution still pending.
- ` validation:quality-7 ` Future validation is unexecuted. Repeat this quality rule on a matched eligible population, including newly admitted records. Confirm the owner-approved tolerance. Zero new violations is a suggested safety condition. Acknowledgment means understood, with resolution still pending.
- ` validation:consumer-safety ` Future validation is unexecuted. Compare schema/type checks, unique event keys, ordering and resource headroom before/after on matched windows. Include newly admitted records and an unaffected control. Set explicit tolerances with the owner before implementation. Acknowledgment means understood, with resolution still pending.
- ` rollback:recoverability ` Rollback classification is referenced\_recoverability\_unverified. Confirm available contents, restoration prerequisites and residual data risks. Acknowledgment means understood, with resolution still pending.
- ` readiness:conditional ` Conditional engineering readiness persists after endorsement. Acknowledgment leaves evidence and safety prerequisites unresolved. Acknowledgment means understood, with resolution still pending.
- ` unknown:model_assumption_0 ` The previous behavior \(\`WHERE TRUE\`\) reflects the intended required contract for \`normalize\_transform\`. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:model_assumption_1 ` No unrelated predicates or permission guards in \`normalize\_transform\` need to be altered alongside this filter condition. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:model_missing_0 ` Full unredacted source code of \`normalize\_transform\` \(only a sanitized diff is available in R1\). Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:model_missing_1 ` Event-level samples verifying which specific records were excluded by the predicate. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:model_missing_2 ` Business policy confirming whether \`'delivered'\` status records are required downstream. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:business_policy ` Authoritative business eligibility for the proposed population is unestablished. A count ratio or output minimum does not establish which records should be included. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:current_state ` Captured observations do not establish the current deployed state or artifact recoverability. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:complete_source ` The complete source/query and exact editable source file are unavailable for at least one target. A captured diff is not a complete query. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` rollback:recoverability ` Which exact rollback contents are recoverable, and which emitted data requires reconciliation? Required evidence Identified pre-change contents, verified availability, restoration prerequisites and a reviewed recovery procedure.

## Competing hypotheses and limitations

- Selected causal step \{'status': 'inferred', 'relation': 'observed\_effect', 'claim\_ids': \['52a3a6bb-f493-5ce4-bb63-25fc432fc563'\], 'to\_component': 'tracking\_mart', 'from\_component': 'normalize\_transform'\}
- Historical/model-proposed hypothesis \{'status': 'contradicted', 'statement': 'Complete matched controls contradict contract\_mismatch at contract\_validate.', 'support\_ids': \[\], 'hypothesis\_id': 'a4d9a7fd-5271-5c6b-8aa6-21a5a02b792a', 'contradiction\_ids': \['e04efee8-a78a-5d90-b139-44a24aae4e61', 'ff0648b5-fd6a-5190-89d5-43467b4de575'\]\}
- Proposed model prose remains unverified. Causal explanation is inferred.
- Captured hashes establish integrity of sanitized observations.
- Unsupported mechanisms and ambiguous operands require abstention.
- Incomplete negative controls require abstention.
- Event-level exclusion membership is unverified without matched event samples.
- Assessment uses immutable retained evidence. Current state, business consequences, monetary impact, SLA, cost and recovery time are unestablished.
- Risk likelihood and severity are unknown. Incident severity and RCA confidence are separate.
- Validation and rollback steps are advisory and unexecuted. Human-review readiness grants no execution authority.
- Model prose is untrusted advice. Conditional scenarios are not verified future outcomes.
- This policy conservatively requires human confirmation of business eligibility and current state for every proposed intervention.
- Package generation uses retained evidence and zero external AI operations.
- Actor identity reflects the authenticated shared capability or session. Individual engineer identity requires an individually authenticated identity provider.
- Reasoning summaries are concise evidence/proposal attributions. Model rationale and predictions retain their original uncertainty.
- Currentness and decision history are separate read-time projections over immutable package contents.

## Source identities and evidence

- origin native
- investigation\_id c7f455af-1d29-4775-94ec-9b5f99a39733
- verification\_id 75e5245a-5e18-4d3a-9852-aee5b3ba6189
- verification\_sha256 1264cf0b6173e458671057df87f2ed81cea4b507b762480e2a3ac1b5a7e6f669
- source\_sha256 78d9ceb806f4a520a373e39c3831ef5cdb2d6ba2fbad88dda4b1d90816ea374f
- source\_version 78d9ceb806f4a520a373e39c3831ef5cdb2d6ba2fbad88dda4b1d90816ea374f
- context\_sha256 5cef118515b11c560cef03e8281932c1c7621cc426091d174a84ccc9bd51ec21
- source\_policy \{'verification': \{'scoring': \{'margin': 15, 'version': 'confidence-h2-v1', 'high\_band': 80, 'threshold': 70, 'medium\_band': 60, 'mechanism\_cap': 49, 'incomplete\_cap': 69, 'missing\_penalty': 15, 'temporal\_weight': 20, 'mechanism\_weight': 30, 'dependency\_weight': 15, 'alternative\_weight': 15, 'corroboration\_weight': 20, 'contradiction\_penalty': 25\}, 'version': 'evidence-verifier-v1', 'required': 'mechanism,time,directed\_path,effect,symptom,essential\_claims,negative\_controls,rival', 'integrity': 'canonical-v1', 'mechanisms': \{'other': 'unsupported mechanism', 'mapping': 'unsupported without an independently bound expected mapping', 'filtering': 'applied bounded exclusion predicate, preceding applied artifact, matched eligible/output loss', 'throttling': 'unfiltered source request 429 count with a separately captured rate breach', 'duplication': 'positive matched duplicate rule and duplicate input count at the rule owner', 'demand\_change': 'unsupported without an independently bound demand observation', 'contract\_mismatch': 'positive matched violations at rule owner or typed source revision, stable expected contract, compatible prior population and observed incompatible rejected population', 'dependency\_failure': 'failed upstream run with observed downstream impact'\}, 'predicates': 'typed-v2', 'maximum\_hops': 3, 'maximum\_calls': 12, 'scoring\_sha256': '4cb3bcc7cb7ff11dac0d74c932d5e2d5f66976af09e3baeebfe087e1f3fc70b7', 'confidence\_kind': 'uncalibrated\_heuristic', 'partial\_absence': 'unverified', 'security\_sha256': 'c14523dead5646b8012256c871d92354aed9e7039db5da53dde982dbbddd42c1', 'redaction\_sha256': '5526e3244474c9bd9cb61fc3319ee0646440483fa4865e5066ecd2f6fd93bf20', 'exclusion\_pattern': "WHERE\\\\s\+\[a-zA-Z\_\]\[a-zA-Z0-9\_\]\*\\\\.payload\\\\s\*-&gt;&gt;\\\\s\*'\[a-zA-Z\_\]\[a-zA-Z0-9\_\]\*'\\\\s\*\(?:&lt;&gt;\|\!=\)\\\\s\*'\[^'\\\\n\]\{1,80\}'", 'signal\_arithmetic': 'detector\_json\_with\_postgres\_numeric\_projection', 'historical\_ambiguity': 'unverified', 'implementation\_sha256': \{'causal': 'b35f29767179fa3fb5ed69851ac93adb6d2602f7807d18fc07a87e2a0a1d6e21', 'ledger': '3d691338c24e9fae6e5e7d512c3665378e0f175e90bdeef2624c3afdb2ec4f32', 'report': '91776a2913eebdcbfbb3b7691dadfe101959d4fde6739f69cf740294ae6ffbf2', 'contracts': '5bcfae08cb42d78fff20a1f2e5ecc110c438286c51ca72a5e89e964ea4404f6d', 'validator': '5f5e84ac75281d3b8fdaef8034a330306b11c1941a7e1c54f85040475f79a609', 'confidence': '8bec35947952aa158f778104ffe7f335253a634942072e979dc37479063117eb'\}, 'maximum\_capture\_bytes': 8192, 'input\_contracts\_sha256': \{'tools': 'f71b37ce341f9ac9e749f5d73f5b3865345e90690ea643a8fbed98eeff05b742', 'contracts': '0bfe175982aefc2dfb7f1bced95588c0129c9d9b01a3d94a55c5606a509d82c4', 'tool\_contracts': '6d356c91de0e9e9d18ab422a3546488e45f656bf4494b1dcf21da8020738c7e2'\}, 'maximum\_snapshot\_bytes': 2000000\}, 'original\_snapshot\_sha256': '387e4898247f553ec1664bcfa7bec8c37b9500a71829bed8b99607ceed688192'\}
- policy\_version engineering-approval-package-1
- recommendation\_id 6050125d-057d-4a3f-9e0c-08ac4cc489a7
- recommendation\_sha256 f624c217f1efa123a706fc36bfbc265d8cdc876a71c5c5206c9b23a016b30ce7
- assessment\_id 30bcec80-424b-41e7-8ec7-f79cf19fff47
- assessment\_sha256 c3ce6a0b2639d618e3d6f0d8921678c1318123cb847c0d6907bd07d5abea7c2c
- assessment\_policy\_version engineering-assessment-1
- capture\_sha256 78d9ceb806f4a520a373e39c3831ef5cdb2d6ba2fbad88dda4b1d90816ea374f
- attribution\_sha256 4bbfc2d6ebe10d3fc9b27221c28a0209bf8aa7f1f78ae1da2b51c0b1d99f4e3d
- Evidence ` native:change:181244bcc0d1ae72bcf230d0a67d3246808d320d34d1444628fb3232776614c6 ` · native · captures ef2b4fb8-9faa-400d-9e9d-1a471aae806b · SHA-256 `e8d00da728e4d3014aa8014b42b4535381dafdaf056415cad44c1938fe8ac83b`
- Evidence ` native:count:43ffb1c8d78a1e53063ffe641a852b922a847d238423813bc04afcd5d28a64f4 ` · native · captures cad066b5-5ded-4a52-a1d9-f619c8a3b4b9 · SHA-256 `fa6b5e3cb90ff9dddb6c265cae9de535bd9a51e9a187e57c08fcf1441b0e38a4`
- Evidence ` native:count:51ace5d3ef7d86b4fe02556f1d190930b7cc86bb1dfd0453bae75becad7b68c3 ` · native · captures cad066b5-5ded-4a52-a1d9-f619c8a3b4b9 · SHA-256 `ab5ad809d343acde9e1e969e9206f95cd2fe1bd78b8d0b5e7880c4366775c2d7`
- Evidence ` native:count:8a2061971b06e7701311a22f9581f325af504ebd52935eac654059a0e23118c0 ` · native · captures cad066b5-5ded-4a52-a1d9-f619c8a3b4b9 · SHA-256 `1bfe38c67e3c36b178b464f80bf5bfc006830a0669260b0d525655e35b40c95b`
- Evidence ` native:edge:08a3c941e9fc5e68c17a10ae4c2d2e4f8070460a63128e073dfa97eeed9de68f ` · native · captures 176facb1-632c-4473-9617-c13509f8e049 · SHA-256 `ce3bf10a134233f992425feaefb99df626da25aee4fb7f7bdc7bfe1252a69bbd`
- Evidence ` native:edge:8d1a02b361d959de07b1cc281d619e34bafc98b4bf3abc02efe380da3b42a2eb ` · native · captures 176facb1-632c-4473-9617-c13509f8e049 · SHA-256 `ab8a430f13460b2f14e0a7dba170c64addf157a07d1bd3b6e75f32a062a24afa`
- Evidence ` native:edge:e84bfde238d179b79d30f50faeaf9e64285072ddfcdbe7255e047235321240c5 ` · native · captures 176facb1-632c-4473-9617-c13509f8e049 · SHA-256 `ed8a5b58a626fdaa175848e8b7038ee2f47e04615e956068304fa13444d3e472`
- Evidence ` native:metric:48555b6b24a8a619a573ba5f2e18733fd39d3490d446fe0f9f45bf8cb224e9a7 ` · native · captures 4b84f4a2-5649-4fb8-9db4-de7f7a32fc23 · SHA-256 `5ad55a43c277724a61f4691241ffa9b402a20046f2922710ef9a0945bf8c185b`
- Evidence ` native:metric:bb24cb14d24946ba8d6734414255aa0476ccae4fbe48a03bccb9beda787ac24a ` · native · captures 4b84f4a2-5649-4fb8-9db4-de7f7a32fc23 · SHA-256 `f787270501e08091ce3f7d5cab16b19cc1f5bc0b35deea24048d2d402637a087`
- Evidence ` native:metric:efb58b7a49ef3170651241d73771c56ff61aabac191a2d88c22f3b2baccefb73 ` · native · captures 4b84f4a2-5649-4fb8-9db4-de7f7a32fc23 · SHA-256 `8fd58be4c4addacde42249b58c38d8fed15caab6d5882f97d27017667c832a15`
- Evidence ` native:quality:3ffdfa599144f541f0dbb3657ffb6722037c7f2968e02c3a5631f0e282f79a09 ` · native · captures d7c89bd2-8903-4136-a440-63f9008f8f62 · SHA-256 `7ba4ad37c3f378ad0a46f2e545b486ea658486f8a2a8a83b8a8811f2deb95e51`
- Evidence ` native:quality:4bfa5ea052359d240c1cacdb56ec927ebee1dca5367197f97f8cd96ee9f2e133 ` · native · captures d7c89bd2-8903-4136-a440-63f9008f8f62 · SHA-256 `31d9bdf008f45c6b2906c625b124574834a372622432f1a9c1ddd5d56d3a6319`
- Evidence ` native:quality:a8edf4e9d973bb7477000a678043a7ca35b2b0c5de3e5f23e84565f1332af2d6 ` · native · captures d7c89bd2-8903-4136-a440-63f9008f8f62 · SHA-256 `f2f8b3f0c3f4a3917f858fd758758cd9d745019c013a78fa74cf03cb82c0de04`
- Evidence ` native:operational:dependencies/0 ` · native · captures 176facb1-632c-4473-9617-c13509f8e049 · SHA-256 `3fc51b069e751f98f4f7a7236dea48721d6181d928303b46a07ecb4c47afece7`
- Evidence ` native:operational:dependencies/1 ` · native · captures 176facb1-632c-4473-9617-c13509f8e049 · SHA-256 `e3797ab4650571451c1c860e0b22c5400be9ba199b804b1b6176cb6836ba6e62`
- Evidence ` native:operational:dependencies/2 ` · native · captures 176facb1-632c-4473-9617-c13509f8e049 · SHA-256 `d5c26ab16e42c0dd2eec2207a3dd22daf40dafb26f40f2e9dc937abc20914acb`
- Evidence ` native:operational:observed_populations/0 ` · native · captures 57132fac-b3cb-432b-8ad3-177197112c23 · SHA-256 `9ad6cec6e05541a600d4ef669ee79e719025e39e3765f7140f410578ef93fab4`

## Actual provider attribution

| Stage | Provider/model | Mode | Operation | Status | Total tokens | Cost USD/source | Request |
|---|---|---|---|---|---|---|---|
| rca | gemini/gemini-helium | live | count\_tokens | ok | None | None/unknown | 7834e616-1c75-4b40-8763-b7317f0d31c5 |
| rca | gemini/gemini-helium | live | generate | ok | 4460 | 0.000000/free\_tier | 5488d16c-e29e-4998-a8f7-47532e1de6f6 |
| recommendation | gemini/gemini-helium | live | count\_tokens | ok | None | None/unknown | 3dc2a40d-3b5c-48dd-b716-036d757a5542 |
| recommendation | gemini/gemini-helium | live | generate | ok | 4084 | 0.000000/free\_tier | b1ae2105-fe49-4baa-a63e-de14786541ab |

## Append-only decision history

### Decision 1 · approve

Record `60532152-c05d-4746-a947-3c9ee6fdc2fd` · package digest `334c44430f7a8db45c34ffaaa311b1ed01388793449fb3f74c7e6b2add7d0c55`
Actor shared\_operator operator · authenticated\_test. Individual engineer identity False.
Server time 2026-12-26T10:25:36.204205Z. Endorsement conditional. Status not_applied.
Rationale Automated Phase 05E authenticated qualification review. Simulated endorsement, no external human acceptance or execution.
Prior decision None. Reconsideration None.
Acknowledged conditions boundary:not\_applied, prerequisite:business\_policy, prerequisite:complete\_source, prerequisite:current\_state, prerequisite:model\_assumption\_0, prerequisite:model\_assumption\_1, prerequisite:model\_missing\_0, prerequisite:model\_missing\_1, prerequisite:model\_missing\_2, readiness:conditional, risk:compatibility, risk:contract, risk:data\_loss, risk:disruption, risk:duplicates, risk:irreversibility, risk:ordering, risk:resources, risk:security, risk:unintended\_inclusion, rollback:recoverability, validation:consumer-safety, validation:metric-1, validation:metric-2, validation:population-3, validation:population-4, validation:preconditions, validation:quality-5, validation:quality-6, validation:quality-7

### Decision 2 · request\_investigation

Record `582d7e82-bc53-41ac-a4f1-e4474ce8f950` · package digest `334c44430f7a8db45c34ffaaa311b1ed01388793449fb3f74c7e6b2add7d0c55`
Actor shared\_operator operator · runtime. Individual engineer identity False.
Server time 2026-12-26T17:22:34.591952Z. Endorsement not\_endorsed. Status not_applied.
Rationale The filtering diagnosis is supported by captured evidence. Further investigation is required to confirm business eligibility, complete SQL source, event-level reconciliation and rollback recoverability before endorsing the proposed correction.
Prior decision 60532152-c05d-4746-a947-3c9ee6fdc2fd. Reconsideration Replacing the previous simulated test decision with a genuine human engineering review..
Acknowledged conditions

Follow-up handoff requires manual investigation. Provider operations 0.
- Can the responsible engineer confirm delivered-event eligibility, provide the complete transformation SQL, reconcile missing event identities, and verify rollback recoverability before approving the proposed correction? Required evidence Bind the requested evidence to a new recommendation and assessment before package supersession.

Currentness limitations
