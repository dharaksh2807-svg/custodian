# CUSTODIAN engineering approval package

Package `3d35bc62-ac12-432e-b410-ab2f785dc04b` · revision 1
Package SHA-256 `b1ffff4a76aceaff9cf53a1240c7c73342b627145e72a4b71c8c6e0e074ac88d`

Engineering readiness **conditional**
Effective review **test\_decision\_only**
Current package **True** · status **not_applied**

Human review requires resolution of the listed policy, source, current-state and recovery prerequisites.

## Incident and selected RCA

tracking\_mart completeness\_ratio degradation
Selected outcome diagnosed. Original investigation state inconclusive.
Components normalize\_transform, tracking\_mart
Abnormal signal \{'baseline': 1, 'observed': 0.666666666666667, 'severity': 'medium', 'threshold': 4, 'window\_end': '2026-12-20T02:41:30\+00:00', 'metric\_name': 'completeness\_ratio', 'reason\_code': 'persistent', 'component\_id': 'tracking\_mart', 'window\_start': '2026-12-20T02:41:00\+00:00', 'classification': 'real\_incident'\}
Selected RCA \{'claim\_ids': \['f69acd77-e40e-49df-bbc4-965584db806b', '19c00f48-d923-4feb-8a3a-80b3e23c2eea', '9bb6d78e-45e6-4567-8b8c-16f7649a44f5', '51f00a51-df15-40c3-988c-4ac6c7b34db3', '97f745bb-b3cd-4842-96e2-61a16ce17c4f'\], 'statement': 'normalize\_transform has observed support for filtering. Causal explanation is inferred.', 'component\_id': 'normalize\_transform', 'mechanism\_code': 'filtering'\}
Confidence score 100, kind heuristic, band high.
Host-qualified evidence-strength heuristic. Statistical calibration is unestablished.

## Evidence-grounded summary

- **evidence\_supported** Selected host verification outcome is diagnosed. Evidence native:change:3f95e7ff80624fac1bbf239f5fa31e1e682f9800c32c219716aff437a077eac3, native:count:1dfce7b5faf71cba59971c21babb5caab994b1681d4f7c2ee66f5fe0d1187339, native:count:5694dcebf3af68873fdb6aca1527ec2d1bc1f7c4f4c173403b9e1392801dc938, native:count:f6b266f3a288cdb9caa7ae4cb52765e430d3c944bbb2baead021306184646d29, native:edge:204c1a1da79ec243afa2bda77834e7e9885564ec16effa8fb4a69a50375cb504, native:edge:23457f968ca63acf5ac8ccbafa4540ca3670d05685ae3af0f4bb63032c981c86, native:edge:50a7c714289160bbe4d8786c90bf232e9bf361e229c8f225a928aeaaab1e5f74, native:metric:25a06aee69b1e6b0746d27af98de702dc2d1a02ba44b7f0868d1bb9b5fab9d67, native:metric:80ccab456b8609562e1d693b2a605bde7d6ff072ef18da55cad65a618162f6fa, native:metric:864d81091737fb40eb0ae4a57039a201736734687616da0817d06c326bd96ab8, native:quality:9852b97d85ab742bc365f06990fd6b7cc5676751c6c171ab03548aabc68d8569, native:quality:e4d944fe2c8974e4dbc782451ae1041bf12c8d1780f9d5796441d415c7bc8d5b, native:quality:eb905a9ca46b4e1daac19246036384199c108326cec9c19b74d9141385fa0dd6
- **host\_calculation** Population 2f4c3a96-e3c8-5833-ab8f-3305de063963 has 90 accepted inputs and 60 distinct\_emitted outputs, with shortfall 30. This population remains separate from all other windows and stages. Evidence native:count:5694dcebf3af68873fdb6aca1527ec2d1bc1f7c4f4c173403b9e1392801dc938, native:operational:observed\_populations/0
- **host\_calculation** Population 3a8272e3-dc04-5578-af80-1c5ed6d31053 has 90 accepted inputs and 60 distinct\_emitted outputs, with shortfall 30. This population remains separate from all other windows and stages. Evidence native:count:1dfce7b5faf71cba59971c21babb5caab994b1681d4f7c2ee66f5fe0d1187339
- **host\_calculation** Population c040cb5c-5a63-5bae-8f35-098738ed108d has 90 accepted inputs and 90 distinct\_emitted outputs, with shortfall 0. This population remains separate from all other windows and stages. Evidence native:count:f6b266f3a288cdb9caa7ae4cb52765e430d3c944bbb2baead021306184646d29
- **host\_calculation** Counts and ratios are per captured population. Stages and windows are never summed. An input/output gap does not identify event membership or recoverable records. Accepted inputs can include previously emitted or duplicate records. Native output arithmetic uses captured distinct emitted event counts, never an unlabelled downstream count that may have shipment grain. Evidence native:count:5694dcebf3af68873fdb6aca1527ec2d1bc1f7c4f4c173403b9e1392801dc938, native:operational:observed\_populations/0, native:count:1dfce7b5faf71cba59971c21babb5caab994b1681d4f7c2ee66f5fe0d1187339, native:count:f6b266f3a288cdb9caa7ae4cb52765e430d3c944bbb2baead021306184646d29
- **evidence\_supported** Reachability uses captured dated edges at observed boundaries only. Missing edges and current topology remain unknown. Reachability does not establish actual impact. Evidence native:edge:23457f968ca63acf5ac8ccbafa4540ca3670d05685ae3af0f4bb63032c981c86
- **missing\_evidence** Some count records lack a component or window. Preserve their run identities without inventing stage or time bindings. Evidence
- **observed** Captured change fragment for normalize\_transform. WHERE r.payload-&gt;&gt;'status' &lt;&gt; 'delivered' Evidence native:change:3f95e7ff80624fac1bbf239f5fa31e1e682f9800c32c219716aff437a077eac3
- **conditional\_advice** Closing the observed count shortfall is a conditional scenario. No recovered record count or future completeness is verified. Evidence native:count:5694dcebf3af68873fdb6aca1527ec2d1bc1f7c4f4c173403b9e1392801dc938, native:operational:observed\_populations/0, native:count:1dfce7b5faf71cba59971c21babb5caab994b1681d4f7c2ee66f5fe0d1187339, native:count:f6b266f3a288cdb9caa7ae4cb52765e430d3c944bbb2baead021306184646d29
- **evidence\_supported** Zero observed quality violations describe only the captured rules and populations. They establish neither future quality nor coverage of newly admitted records. Evidence native:quality:9852b97d85ab742bc365f06990fd6b7cc5676751c6c171ab03548aabc68d8569, native:quality:e4d944fe2c8974e4dbc782451ae1041bf12c8d1780f9d5796441d415c7bc8d5b, native:quality:eb905a9ca46b4e1daac19246036384199c108326cec9c19b74d9141385fa0dd6

## Observed populations

| Population | Component | Input basis | Inputs | Output basis | Outputs | Shortfall | Output/input |
|---|---|---|---|---|---|---|---|
| 2f4c3a96-e3c8-5833-ab8f-3305de063963 | normalize\_transform | accepted | 90 | distinct_emitted | 60 | 30 | 66.67% |
| 3a8272e3-dc04-5578-af80-1c5ed6d31053 | None | accepted | 90 | distinct_emitted | 60 | 30 | 66.67% |
| c040cb5c-5a63-5bae-8f35-098738ed108d | None | accepted | 90 | distinct_emitted | 90 | 0 | 100.00% |
Observed completeness\_ratio at tracking\_mart. current 66.67%, baseline 100.00%, deviation -33.33 percentage points. Current population 2f4c3a96-e3c8-5833-ab8f-3305de063963, comparison c040cb5c-5a63-5bae-8f35-098738ed108d.
Observed completeness\_ratio at tracking\_mart. current 66.67%, baseline 100.00%, deviation -33.33 percentage points. Current population 3a8272e3-dc04-5578-af80-1c5ed6d31053, comparison c040cb5c-5a63-5bae-8f35-098738ed108d.

Populations remain separate. Count gaps leave event eligibility and recoverability unresolved.

## Conditional improvement and change reach

- Population 2f4c3a96-e3c8-5833-ab8f-3305de063963. Conditional additional outputs 30. Assumptions Business policy confirms these inputs should produce outputs. The intervention removes the complete cause without bypassing valid guards. The affected population is bound to the proposed intervention target. Source records remain available and replay is safe and idempotent. Matched event identities establish eligibility and exclude already emitted records.
- Population 3a8272e3-dc04-5578-af80-1c5ed6d31053. Conditional additional outputs 30. Assumptions Business policy confirms these inputs should produce outputs. The intervention removes the complete cause without bypassing valid guards. The affected population is bound to the proposed intervention target. Source records remain available and replay is safe and idempotent. Matched event identities establish eligibility and exclude already emitted records.
- Potential reach at 2026-12-20T02:40:00Z. normalize\_transform → tracking\_mart. Evidence native:edge:23457f968ca63acf5ac8ccbafa4540ca3670d05685ae3af0f4bb63032c981c86
- Potential reach at 2026-12-20T02:40:30Z. normalize\_transform → tracking\_mart. Evidence native:edge:23457f968ca63acf5ac8ccbafa4540ca3670d05685ae3af0f4bb63032c981c86
- Potential reach at 2026-12-20T02:41:00\+00:00. normalize\_transform → tracking\_mart. Evidence native:edge:23457f968ca63acf5ac8ccbafa4540ca3670d05685ae3af0f4bb63032c981c86
- Potential reach at 2026-12-20T02:41:00Z. normalize\_transform → tracking\_mart. Evidence native:edge:23457f968ca63acf5ac8ccbafa4540ca3670d05685ae3af0f4bb63032c981c86

## Proposed intervention

**Model-proposed advice** Review the filter clause in the normalize\_transform component and adjust it to retain records with status 'delivered' when they are required for downstream completeness. For example, remove or relax the condition \`WHERE r.payload-&gt;&gt;'status' &lt;&gt; 'delivered'\` if business rules allow delivered records to flow downstream.

Model rationale The only observed change between runs with full \(90\) and partial \(60\) downstream counts is the filter that excluded delivered records, as shown by the sanitized diff. Removing this filter restores the missing 30 records, directly addressing the completeness shortfall.

- Target normalize\_transform · captured version 1af5d9491a915312d26261fce176c9025d48087a9afebd2feb10d03f3403f516

## Risks and prerequisites

- **compatibility** A target change can alter a downstream consumer's assumptions. Consequence Dependent outputs may become incompatible or inconsistent. Prerequisite Review the reachable consumer contracts against the exact proposed change. Severity unknown. Likelihood unknown.
- **disruption** Changing the target may interrupt processing during transition. Consequence In-flight windows may fail or remain partially processed. Prerequisite Identify the change boundary and verify handling of in-flight work before implementation. Severity unknown. Likelihood unknown.
- **irreversibility** Reverting code or configuration does not undo emitted data or side effects. Consequence Previously emitted records may require a separate restoration plan. Prerequisite Identify a recoverable preimage and data restoration prerequisites before any change. Severity unknown. Likelihood unknown.
- **data\_loss** Changing row selection or transformation can omit eligible records. Consequence Valid records may remain missing or be discarded. Prerequisite Compare eligible event identities and preserve all unrelated guards. Severity unknown. Likelihood unknown.
- **unintended\_inclusion** Relaxing selection may admit records outside business policy. Consequence Invalid or unauthorized populations may enter downstream data. Prerequisite Confirm business eligibility and the complete source before relaxing selection. Severity unknown. Likelihood unknown.
- **duplicates** Changed selection or reprocessing may emit an existing event again. Consequence Downstream aggregates may double count records. Prerequisite Prove event-key uniqueness and idempotency with matched input/output samples. Severity unknown. Likelihood unknown.
- **contract** Newly emitted or modified records may violate a consumer contract. Consequence Consumers may reject records or silently misinterpret fields. Prerequisite Check required fields, types and consumer compatibility on the proposed population. Severity unknown. Likelihood unknown.
- **replay** Replay or downstream re-injection can bypass upstream validation and duplicate prior outputs. Consequence Consumers can observe inconsistent history or duplicate records. Prerequisite Establish retained source, deduplication keys, ordering, eligibility and a reconciliation boundary. Severity unknown. Likelihood unknown.
- **ordering** Late or newly admitted events may violate event ordering. Consequence Sequence-dependent consumers may compute inconsistent state. Prerequisite Compare event and processing order for matched keys, including late-arrival cases. Severity unknown. Likelihood unknown.
- **resources** Additional output or changed capacity settings may increase resource use. Consequence Processing, memory or storage headroom may be exhausted. Prerequisite Measure the matched-window volume and available headroom before choosing an operating limit. Severity unknown. Likelihood unknown.
- **unverified\_assumption** Delivered records are valid for downstream analytics
- **unverified\_assumption** No other hidden filters are removing records
- **missing\_evidence** Exact source file path and line number where the filter clause is defined
- **missing\_evidence** Business policy specifying whether delivered records should be excluded
- **missing\_evidence** Full test suite to validate that relaxing the filter does not introduce downstream quality issues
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

Observable completeness\_ratio. Population Current run 2f4c3a96-e3c8-5833-ab8f-3305de063963, 2026-12-20T02:41:00Z to 2026-12-20T02:41:30Z. Comparison run c040cb5c-5a63-5bae-8f35-098738ed108d, 2026-12-20T02:40:00Z to 2026-12-20T02:40:30Z..
Baseline 1.0. Current 0.6666666666666666.
Acceptance For a new matched-duration, policy-eligible population, compare completeness\_ratio against the captured balanced comparison 1.0. This target is conditional on equivalent inputs, denominators and business eligibility.
Threshold basis observed_comparison. Executability requires_new_observation. Result not_executed.
Failure The matched comparison is missed, the denominator changes, or eligibility/quality checks fail.
Prerequisites Confirm comparable population and unchanged metric definition. Confirm authoritative policy before accepting the comparison as a target.
Evidence native:metric:25a06aee69b1e6b0746d27af98de702dc2d1a02ba44b7f0868d1bb9b5fab9d67, native:metric:864d81091737fb40eb0ae4a57039a201736734687616da0817d06c326bd96ab8

### metric-2 · post_change

Observable completeness\_ratio. Population Current run 3a8272e3-dc04-5578-af80-1c5ed6d31053, 2026-12-20T02:40:30Z to 2026-12-20T02:41:00Z. Comparison run c040cb5c-5a63-5bae-8f35-098738ed108d, 2026-12-20T02:40:00Z to 2026-12-20T02:40:30Z..
Baseline 1.0. Current 0.6666666666666666.
Acceptance For a new matched-duration, policy-eligible population, compare completeness\_ratio against the captured balanced comparison 1.0. This target is conditional on equivalent inputs, denominators and business eligibility.
Threshold basis observed_comparison. Executability requires_new_observation. Result not_executed.
Failure The matched comparison is missed, the denominator changes, or eligibility/quality checks fail.
Prerequisites Confirm comparable population and unchanged metric definition. Confirm authoritative policy before accepting the comparison as a target.
Evidence native:metric:80ccab456b8609562e1d693b2a605bde7d6ff072ef18da55cad65a618162f6fa, native:metric:864d81091737fb40eb0ae4a57039a201736734687616da0817d06c326bd96ab8

### population-3 · post_change

Observable Matched input/output event reconciliation. Population 2f4c3a96-e3c8-5833-ab8f-3305de063963.
Baseline None. Current \{'basis': 'accepted', 'input': 90, 'output': 60\}.
Acceptance Account for every eligible input as one unique output or an explicitly policy-authorized rejection. Reconcile event identities within the same stage and window.
Threshold basis engineering_suggestion. Executability requires_new_observation. Result not_executed.
Failure Unexplained missing, duplicate or out-of-policy outputs remain.
Prerequisites Obtain event-level eligibility and stable deduplication keys. Bind missing stage/window information before comparison.
Evidence native:count:5694dcebf3af68873fdb6aca1527ec2d1bc1f7c4f4c173403b9e1392801dc938, native:operational:observed\_populations/0

### population-4 · post_change

Observable Matched input/output event reconciliation. Population 3a8272e3-dc04-5578-af80-1c5ed6d31053.
Baseline None. Current \{'basis': 'accepted', 'input': 90, 'output': 60\}.
Acceptance Account for every eligible input as one unique output or an explicitly policy-authorized rejection. Reconcile event identities within the same stage and window.
Threshold basis engineering_suggestion. Executability requires_new_observation. Result not_executed.
Failure Unexplained missing, duplicate or out-of-policy outputs remain.
Prerequisites Obtain event-level eligibility and stable deduplication keys. Bind missing stage/window information before comparison.
Evidence native:count:1dfce7b5faf71cba59971c21babb5caab994b1681d4f7c2ee66f5fe0d1187339

### quality-5 · regression

Observable contract violations. Population 2f4c3a96-e3c8-5833-ab8f-3305de063963.
Baseline None. Current \{'total': 90, 'violations': 0\}.
Acceptance Repeat this quality rule on a matched eligible population, including newly admitted records. Confirm the owner-approved tolerance. Zero new violations is a suggested safety condition.
Threshold basis engineering_suggestion. Executability requires_new_observation. Result not_executed.
Failure New violations occur, rule coverage changes or the quality sample excludes newly admitted records.
Prerequisites Confirm rule definition and acceptable tolerance.
Evidence native:quality:9852b97d85ab742bc365f06990fd6b7cc5676751c6c171ab03548aabc68d8569

### quality-6 · regression

Observable sequence violations. Population 2f4c3a96-e3c8-5833-ab8f-3305de063963.
Baseline None. Current \{'total': 30, 'violations': 0\}.
Acceptance Repeat this quality rule on a matched eligible population, including newly admitted records. Confirm the owner-approved tolerance. Zero new violations is a suggested safety condition.
Threshold basis engineering_suggestion. Executability requires_new_observation. Result not_executed.
Failure New violations occur, rule coverage changes or the quality sample excludes newly admitted records.
Prerequisites Confirm rule definition and acceptable tolerance.
Evidence native:quality:e4d944fe2c8974e4dbc782451ae1041bf12c8d1780f9d5796441d415c7bc8d5b

### quality-7 · regression

Observable duplicate violations. Population 2f4c3a96-e3c8-5833-ab8f-3305de063963.
Baseline None. Current \{'total': 90, 'violations': 0\}.
Acceptance Repeat this quality rule on a matched eligible population, including newly admitted records. Confirm the owner-approved tolerance. Zero new violations is a suggested safety condition.
Threshold basis engineering_suggestion. Executability requires_new_observation. Result not_executed.
Failure New violations occur, rule coverage changes or the quality sample excludes newly admitted records.
Prerequisites Confirm rule definition and acceptable tolerance.
Evidence native:quality:eb905a9ca46b4e1daac19246036384199c108326cec9c19b74d9141385fa0dd6

### consumer-safety · regression

Observable Consumer contract, duplicate keys and event ordering. Population Changed target and captured reachable consumers, with unaffected control windows.
Baseline None. Current None.
Acceptance Compare schema/type checks, unique event keys, ordering and resource headroom before/after on matched windows. Include newly admitted records and an unaffected control. Set explicit tolerances with the owner before implementation.
Threshold basis engineering_suggestion. Executability requires_information. Result not_executed.
Failure Any agreed tolerance is exceeded or a reachable consumer is unobserved.
Prerequisites Obtain consumer contracts, resource limits and owner-approved tolerances.
Evidence native:edge:23457f968ca63acf5ac8ccbafa4540ca3670d05685ae3af0f4bb63032c981c86

## Rollback assessment

Classification **referenced_recoverability_unverified**

- Artifact 4355f3f7-8f9c-5e87-8113-3b811e9738a7. Digest None. Availability referenced_recoverability_unverified.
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

- **model\_proposed** Add a downstream enrichment step to re‑inject delivered records
  - Conditional benefit May supply omitted eligible records without changing upstream selection, conditional on retained source and correct event reconciliation.
  - Trade-offs Downstream re-injection can duplicate events, bypass validation and break ordering. A second data path can create inconsistent history while the upstream cause persists.
  - Prerequisites Confirm business policy, consumer contracts and a recoverable pre-change state. Establish event eligibility, retained source, deduplication keys and idempotency. Define ordering and reconciliation boundaries for every affected consumer. Establish restoration prerequisites for the alternative data path.
- **model\_proposed** Adjust downstream components to handle missing delivered records gracefully
  - Conditional benefit May preserve consumer operation while the observed data gap remains.
  - Trade-offs Missing records and biased aggregates can persist while symptoms become less visible. Changed consumer semantics may conflict with authoritative business requirements.
  - Prerequisites Confirm business policy, consumer contracts and a recoverable pre-change state. Obtain explicit owner agreement on acceptable missing-data behavior.
- **conditional\_advice** Defer the intervention while obtaining missing policy, source and recovery evidence.
  - Conditional benefit Avoids changing populations under unresolved eligibility and restoration assumptions.
  - Trade-offs The observed incident may persist while evidence is obtained.
  - Prerequisites Responsible owner decides whether the observed incident permits deferral.

## Review conditions and unresolved questions

- ` boundary:not_applied ` Endorsement records a review decision. Every package and decision stays not\_applied. Acknowledgment means understood, with resolution still pending.
- ` prerequisite:model_assumption_0 ` Delivered records are valid for downstream analytics Acknowledgment means understood, with resolution still pending.
- ` prerequisite:model_assumption_1 ` No other hidden filters are removing records Acknowledgment means understood, with resolution still pending.
- ` prerequisite:model_missing_0 ` Exact source file path and line number where the filter clause is defined Acknowledgment means understood, with resolution still pending.
- ` prerequisite:model_missing_1 ` Business policy specifying whether delivered records should be excluded Acknowledgment means understood, with resolution still pending.
- ` prerequisite:model_missing_2 ` Full test suite to validate that relaxing the filter does not introduce downstream quality issues Acknowledgment means understood, with resolution still pending.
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
- ` risk:replay ` Replay or downstream re-injection can bypass upstream validation and duplicate prior outputs. Required review. Establish retained source, deduplication keys, ordering, eligibility and a reconciliation boundary. Acknowledgment means understood, with resolution still pending.
- ` risk:ordering ` Late or newly admitted events may violate event ordering. Required review. Compare event and processing order for matched keys, including late-arrival cases. Acknowledgment means understood, with resolution still pending.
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
- ` unknown:model_assumption_0 ` Delivered records are valid for downstream analytics Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:model_assumption_1 ` No other hidden filters are removing records Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:model_missing_0 ` Exact source file path and line number where the filter clause is defined Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:model_missing_1 ` Business policy specifying whether delivered records should be excluded Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:model_missing_2 ` Full test suite to validate that relaxing the filter does not introduce downstream quality issues Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:business_policy ` Authoritative business eligibility for the proposed population is unestablished. A count ratio or output minimum does not establish which records should be included. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:current_state ` Captured observations do not establish the current deployed state or artifact recoverability. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:complete_source ` The complete source/query and exact editable source file are unavailable for at least one target. A captured diff is not a complete query. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` rollback:recoverability ` Which exact rollback contents are recoverable, and which emitted data requires reconciliation? Required evidence Identified pre-change contents, verified availability, restoration prerequisites and a reviewed recovery procedure.

## Competing hypotheses and limitations

- Selected causal step \{'status': 'inferred', 'relation': 'observed\_effect', 'claim\_ids': \['4f0a494e-d921-56c0-9384-8110aeecca6d'\], 'to\_component': 'tracking\_mart', 'from\_component': 'normalize\_transform'\}
- Historical/model-proposed hypothesis \{'status': 'contradicted', 'statement': 'Complete matched controls contradict contract\_mismatch at contract\_validate.', 'support\_ids': \[\], 'hypothesis\_id': 'cba4dabb-72b4-5f04-a78b-6da725d98b40', 'contradiction\_ids': \['71506ef9-b42b-5d27-9ed7-51bf825a65d3', '857dc6ec-3414-5af6-b89d-a3d2285a0f88'\]\}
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
- investigation\_id 8e91a12e-0989-4966-a939-47800d20dad2
- verification\_id d9ec3da9-3c30-415b-8fd9-82d35872a738
- verification\_sha256 0a07003261c7e66ecac79fc66af4f3683ba1e39872c50ec7829722b84ff0d484
- source\_sha256 1af5d9491a915312d26261fce176c9025d48087a9afebd2feb10d03f3403f516
- source\_version 1af5d9491a915312d26261fce176c9025d48087a9afebd2feb10d03f3403f516
- context\_sha256 34e0d1881c70df90e0e33e45975548783585c3bbdae5623daa7ce4577a542c7a
- source\_policy \{'verification': \{'scoring': \{'margin': 15, 'version': 'confidence-h2-v1', 'high\_band': 80, 'threshold': 70, 'medium\_band': 60, 'mechanism\_cap': 49, 'incomplete\_cap': 69, 'missing\_penalty': 15, 'temporal\_weight': 20, 'mechanism\_weight': 30, 'dependency\_weight': 15, 'alternative\_weight': 15, 'corroboration\_weight': 20, 'contradiction\_penalty': 25\}, 'version': 'evidence-verifier-v1', 'required': 'mechanism,time,directed\_path,effect,symptom,essential\_claims,negative\_controls,rival', 'integrity': 'canonical-v1', 'mechanisms': \{'other': 'unsupported mechanism', 'mapping': 'unsupported without an independently bound expected mapping', 'filtering': 'applied bounded exclusion predicate, preceding applied artifact, matched eligible/output loss', 'throttling': 'unfiltered source request 429 count with a separately captured rate breach', 'duplication': 'positive matched duplicate rule and duplicate input count at the rule owner', 'demand\_change': 'unsupported without an independently bound demand observation', 'contract\_mismatch': 'positive matched contract violations and rejection at the rule owner', 'dependency\_failure': 'failed upstream run with observed downstream impact'\}, 'predicates': 'typed-v2', 'maximum\_hops': 3, 'maximum\_calls': 12, 'scoring\_sha256': '4cb3bcc7cb7ff11dac0d74c932d5e2d5f66976af09e3baeebfe087e1f3fc70b7', 'confidence\_kind': 'uncalibrated\_heuristic', 'partial\_absence': 'unverified', 'exclusion\_pattern': "WHERE\\\\s\+\[a-zA-Z\_\]\[a-zA-Z0-9\_\]\*\\\\.payload\\\\s\*-&gt;&gt;\\\\s\*'\[a-zA-Z\_\]\[a-zA-Z0-9\_\]\*'\\\\s\*\(?:&lt;&gt;\|\!=\)\\\\s\*'\[^'\\\\n\]\{1,80\}'", 'signal\_arithmetic': 'detector\_json\_with\_postgres\_numeric\_projection', 'historical\_ambiguity': 'unverified', 'implementation\_sha256': \{'causal': '79403c6c1c3b95d0dd81b2dac132922cf270477b0dfcc4749e24d07047ff4866', 'ledger': '778b1bdde1dc240acbbd5acf6f69380092219abb52c9a070edce5b94d91a7304', 'report': '5474f0746cfe0eb834590f2f19d6fb712d6ae0da18617e0b0e7340de17157674', 'validator': '5eaa05007bd12e6cfc4eaf7784f62737ae7398c486be63612aef4da32ccb64f2', 'confidence': '8bec35947952aa158f778104ffe7f335253a634942072e979dc37479063117eb'\}, 'maximum\_capture\_bytes': 8192, 'input\_contracts\_sha256': \{'tools': '65f730e1926050e660e0ebc3941ac48eb92af1d605ef148afb557ccb4723e936', 'contracts': 'c67cf6baf5712b614398fce980cde95e19ba6f4cb52539b75994aafb0e73a430', 'tool\_contracts': '49cd0181f487d9f1681bbb5ce977dac1610f8669a970cfc630267626534bb27c'\}, 'maximum\_snapshot\_bytes': 2000000\}, 'original\_snapshot\_sha256': 'd25fd7f19ff5fb5b04272b5740a97ddec6619d37f13fffb08f710e1c0b62da4e'\}
- policy\_version engineering-approval-package-1
- recommendation\_id 93bbdba3-8778-437e-aba4-07f0634d6892
- recommendation\_sha256 feef3b57dfe0e95e1080665833dd0020b115a212428909d1b7fe939878a581e0
- assessment\_id 6e7f862e-36ae-4399-927d-772d9ff324b1
- assessment\_sha256 fc6b50d018598d865b58eed755f853ec8fa035c43cfa8ea3e25c380c1663bc39
- assessment\_policy\_version engineering-assessment-1
- capture\_sha256 1af5d9491a915312d26261fce176c9025d48087a9afebd2feb10d03f3403f516
- attribution\_sha256 399411961de0d42f2b01a726021c9c7934828fdfe6788fe23d30d7e634366f3b
- Evidence ` native:change:3f95e7ff80624fac1bbf239f5fa31e1e682f9800c32c219716aff437a077eac3 ` · native · captures 03bc5220-7660-4dd4-b40c-d0f595ede35e · SHA-256 `171c2c036bc89215444f901e1c5fccdadf1b6a0bba4218bcd3aab746440a8507`
- Evidence ` native:count:1dfce7b5faf71cba59971c21babb5caab994b1681d4f7c2ee66f5fe0d1187339 ` · native · captures 31ba4e34-e3fa-42d3-bcca-f287b759f8bb · SHA-256 `673dc0c9bb3090fb7e6f309b64b1c0187296adfd0a6fd846701332577bf3b5de`
- Evidence ` native:count:5694dcebf3af68873fdb6aca1527ec2d1bc1f7c4f4c173403b9e1392801dc938 ` · native · captures 31ba4e34-e3fa-42d3-bcca-f287b759f8bb · SHA-256 `dec66254b5ce8ad6e6757178e3c1e4c42a82c083215f2fe9b1ff6b7c9c1e15b3`
- Evidence ` native:count:f6b266f3a288cdb9caa7ae4cb52765e430d3c944bbb2baead021306184646d29 ` · native · captures 31ba4e34-e3fa-42d3-bcca-f287b759f8bb · SHA-256 `4d92507507b19de35a6171899a296f8a33c071dd5562ca69d8a6d6c0243be6fc`
- Evidence ` native:edge:204c1a1da79ec243afa2bda77834e7e9885564ec16effa8fb4a69a50375cb504 ` · native · captures bdb298a2-b91e-43cd-86a9-d600aae5cc5a · SHA-256 `33bcd476314fe474fd013d1ea99a258ab524291cbf24cd2019e5d54d61ada4d2`
- Evidence ` native:edge:23457f968ca63acf5ac8ccbafa4540ca3670d05685ae3af0f4bb63032c981c86 ` · native · captures bdb298a2-b91e-43cd-86a9-d600aae5cc5a · SHA-256 `1a92525c301c3ed585d61e2d4a9026c92c9a7f6ae49f2e8e4516d1d84dc080c5`
- Evidence ` native:edge:50a7c714289160bbe4d8786c90bf232e9bf361e229c8f225a928aeaaab1e5f74 ` · native · captures bdb298a2-b91e-43cd-86a9-d600aae5cc5a · SHA-256 `7dfacd7b1dbf81935675f507e4b619590cfb87a91f8af0c482c2afca0455b068`
- Evidence ` native:metric:25a06aee69b1e6b0746d27af98de702dc2d1a02ba44b7f0868d1bb9b5fab9d67 ` · native · captures 70fae55f-f560-45f0-b064-60f8a56e53a5 · SHA-256 `9ad1a0dd6739993494076c13bff86616019dcb98d40535588c6646330d536ace`
- Evidence ` native:metric:80ccab456b8609562e1d693b2a605bde7d6ff072ef18da55cad65a618162f6fa ` · native · captures 70fae55f-f560-45f0-b064-60f8a56e53a5 · SHA-256 `70a8830ffc36a1a7813fc4f01ee8d336a303c1196e6aaf6de563c39e8d47117a`
- Evidence ` native:metric:864d81091737fb40eb0ae4a57039a201736734687616da0817d06c326bd96ab8 ` · native · captures 70fae55f-f560-45f0-b064-60f8a56e53a5 · SHA-256 `d294d74e00d152edc7bc851135c81d79bc6c5d8051c939b39a7d622e7c98a47a`
- Evidence ` native:quality:9852b97d85ab742bc365f06990fd6b7cc5676751c6c171ab03548aabc68d8569 ` · native · captures ce782b58-cb58-4108-be82-2d75a16a48b7 · SHA-256 `bb2357463625819124b61027f8e59ef14122fa164fc46946cada3a82ea2a6f48`
- Evidence ` native:quality:e4d944fe2c8974e4dbc782451ae1041bf12c8d1780f9d5796441d415c7bc8d5b ` · native · captures ce782b58-cb58-4108-be82-2d75a16a48b7 · SHA-256 `1990f3248de6f6e4fb2da3735e46d010bf1a19bfb5f5996e8e57adb780c5b8a0`
- Evidence ` native:quality:eb905a9ca46b4e1daac19246036384199c108326cec9c19b74d9141385fa0dd6 ` · native · captures ce782b58-cb58-4108-be82-2d75a16a48b7 · SHA-256 `712bcbcbe447dfbe5cda067feb169acc311181880c50f5f42dd6bcbbecf1836c`
- Evidence ` native:operational:dependencies/0 ` · native · captures bdb298a2-b91e-43cd-86a9-d600aae5cc5a · SHA-256 `64d82936e4304d3cb43dc0ea2a841cb78f6c6326b021b7bdd00c7b8c1aa20260`
- Evidence ` native:operational:dependencies/1 ` · native · captures bdb298a2-b91e-43cd-86a9-d600aae5cc5a · SHA-256 `69d5fce504b30d79ee7290d6c3e758ca5a330fa295aa36de61c63489b9f7dfc0`
- Evidence ` native:operational:dependencies/2 ` · native · captures bdb298a2-b91e-43cd-86a9-d600aae5cc5a · SHA-256 `556d7122327d40d45800a4d08fde75115a29b8c5798ffb75a0b15e5fe20dc2cc`
- Evidence ` native:operational:observed_populations/0 ` · native · captures 08317727-0985-4c6a-99b0-b6e2e7958432 · SHA-256 `134bd888fa9160af14e3c805301badd26f167cfff5cd6e9a34104d735acb3c44`

## Actual provider attribution

| Stage | Provider/model | Mode | Operation | Status | Total tokens | Cost USD/source | Request |
|---|---|---|---|---|---|---|---|
| rca | None/gemini-helium | live | count\_tokens | ok | None | None/None | 34ca04c9-df59-494b-94e5-91b70d3ec86c |
| rca | None/gemini-helium | live | generate | error | None | None/None | 794cb577-f06b-4b76-b09c-9d41bca50c19 |
| rca | None/gemini-helium | live | generate | ok | 8864 | None/None | 8eb5f7d8-141e-4a35-8bb4-6515af0a8398 |
| recommendation | groq/openai/gpt-oss-120b | live | generate | ok | 4838 | 0.000000/free\_tier | d8fba380-6a84-4634-9c07-59bce21f9409 |
| recommendation | groq/openai/gpt-oss-120b | live | generate | ok | 4777 | 0.000000/free\_tier | 0a2a2d1f-eb58-4013-b648-f904920350ee |

## Append-only decision history

### Decision 1 · approve

Record `b108a947-ff3d-47f3-8ff1-fbb45c612d04` · package digest `b1ffff4a76aceaff9cf53a1240c7c73342b627145e72a4b71c8c6e0e074ac88d`
Actor shared\_operator operator · authenticated\_test. Individual engineer identity False.
Server time 2026-12-25T13:13:08.860503Z. Endorsement conditional. Status not_applied.
Rationale SIMULATED authenticated test approve for Phase 03 workflow qualification.
Prior decision None. Reconsideration None.
Acknowledged conditions boundary:not\_applied, prerequisite:business\_policy, prerequisite:complete\_source, prerequisite:current\_state, prerequisite:model\_assumption\_0, prerequisite:model\_assumption\_1, prerequisite:model\_missing\_0, prerequisite:model\_missing\_1, prerequisite:model\_missing\_2, readiness:conditional, risk:compatibility, risk:contract, risk:data\_loss, risk:disruption, risk:duplicates, risk:irreversibility, risk:ordering, risk:replay, risk:resources, risk:unintended\_inclusion, rollback:recoverability, validation:consumer-safety, validation:metric-1, validation:metric-2, validation:population-3, validation:population-4, validation:preconditions, validation:quality-5, validation:quality-6, validation:quality-7

### Decision 2 · reject

Record `d4412d23-6894-476e-a8d1-f0c50db7024d` · package digest `b1ffff4a76aceaff9cf53a1240c7c73342b627145e72a4b71c8c6e0e074ac88d`
Actor shared\_operator operator · authenticated\_test. Individual engineer identity False.
Server time 2026-12-25T13:13:08.924890Z. Endorsement not\_endorsed. Status not_applied.
Rationale SIMULATED authenticated test reject for Phase 03 workflow qualification.
Prior decision b108a947-ff3d-47f3-8ff1-fbb45c612d04. Reconsideration SIMULATED reconsideration during authenticated test qualification..
Acknowledged conditions boundary:not\_applied, prerequisite:business\_policy, prerequisite:complete\_source, prerequisite:current\_state, prerequisite:model\_assumption\_0, prerequisite:model\_assumption\_1, prerequisite:model\_missing\_0, prerequisite:model\_missing\_1, prerequisite:model\_missing\_2, readiness:conditional, risk:compatibility, risk:contract, risk:data\_loss, risk:disruption, risk:duplicates, risk:irreversibility, risk:ordering, risk:replay, risk:resources, risk:unintended\_inclusion, rollback:recoverability, validation:consumer-safety, validation:metric-1, validation:metric-2, validation:population-3, validation:population-4, validation:preconditions, validation:quality-5, validation:quality-6, validation:quality-7

### Decision 3 · request\_investigation

Record `0eedc983-87da-48ad-aa2f-f212530c9943` · package digest `b1ffff4a76aceaff9cf53a1240c7c73342b627145e72a4b71c8c6e0e074ac88d`
Actor shared\_operator operator · authenticated\_test. Individual engineer identity False.
Server time 2026-12-25T13:13:08.985085Z. Endorsement not\_endorsed. Status not_applied.
Rationale SIMULATED authenticated test request\_investigation for Phase 03 workflow qualification.
Prior decision d4412d23-6894-476e-a8d1-f0c50db7024d. Reconsideration SIMULATED reconsideration during authenticated test qualification..
Acknowledged conditions boundary:not\_applied, prerequisite:business\_policy, prerequisite:complete\_source, prerequisite:current\_state, prerequisite:model\_assumption\_0, prerequisite:model\_assumption\_1, prerequisite:model\_missing\_0, prerequisite:model\_missing\_1, prerequisite:model\_missing\_2, readiness:conditional, risk:compatibility, risk:contract, risk:data\_loss, risk:disruption, risk:duplicates, risk:irreversibility, risk:ordering, risk:replay, risk:resources, risk:unintended\_inclusion, rollback:recoverability, validation:consumer-safety, validation:metric-1, validation:metric-2, validation:population-3, validation:population-4, validation:preconditions, validation:quality-5, validation:quality-6, validation:quality-7

Follow-up handoff requires manual investigation. Provider operations 0.
- Delivered records are valid for downstream analytics Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- No other hidden filters are removing records Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- Exact source file path and line number where the filter clause is defined Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- Business policy specifying whether delivered records should be excluded Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- Full test suite to validate that relaxing the filter does not introduce downstream quality issues Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- Authoritative business eligibility for the proposed population is unestablished. A count ratio or output minimum does not establish which records should be included. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- Captured observations do not establish the current deployed state or artifact recoverability. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- The complete source/query and exact editable source file are unavailable for at least one target. A captured diff is not a complete query. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- Which exact rollback contents are recoverable, and which emitted data requires reconciliation? Required evidence Identified pre-change contents, verified availability, restoration prerequisites and a reviewed recovery procedure.
- Which event identities prove that replay would exclude already emitted records? Required evidence Bind the requested evidence to a new recommendation and assessment before package supersession.

Currentness limitations
