# CUSTODIAN engineering approval package

Package `fab0c545-65b6-4739-ad08-c7bdae71fd4d` · revision 2
Package SHA-256 `52571bda4d0e801620b3e4959dc0943147d3b7fc8f35a31fcc289b30dfcf73af`

Engineering readiness **conditional**
Effective review **pending**
Current package **True** · status **not_applied**

Human review requires resolution of the listed policy, source, current-state and recovery prerequisites.

## Incident and selected RCA

Medical imaging routing job rejected every item in its scheduled window
Selected outcome diagnosed. Original investigation state diagnosed.
Components queue/burst-dispatcher
Abnormal signal \{'cutoff\_at': '2026-12-26T10:55:00\+00:00', 'description': 'Medical imaging routing job rejected every item in its scheduled window'\}
Selected RCA \{'key': 'candidate\_0', 'expected': 8, 'observed': 16, 'attribute': 'concurrent\_streams', 'component': 'queue/burst-dispatcher', 'mechanism': 'bound\_precondition\_failure', 'predicate': 'at\_most', 'check\_kind': 'rate\_limit', 'effective\_at': '2026-12-26T10:50:00\+00:00', 'evidence\_ref': 'telemetry.json\#/checks/1', 'check\_expected': True, 'check\_observed': False, 'source\_authority': 'read\_only\_snapshot', 'source\_effective\_at': '2026-12-26T10:49:30\+00:00', 'observed\_failure\_component': 'imaging/dicom-router'\}
Confidence score 100, kind uncalibrated\_heuristic, band None.
Calibration remains unestablished.

## Evidence-grounded summary

- **evidence\_supported** Selected host verification outcome is diagnosed. Evidence observations.json\#/facts/1, observations.json\#/facts/2, requirements.json\#/facts/1, requirements.json\#/facts/2, telemetry.json\#/checks/1, telemetry.json\#/checks/2
- **host\_calculation** Counts and ratios are per captured population. Stages and windows are never summed. An input/output gap does not identify event membership or recoverable records. Accepted inputs can include previously emitted or duplicate records. Native output arithmetic uses captured distinct emitted event counts, never an unlabelled downstream count that may have shipment grain. Evidence
- **evidence\_supported** Reachability uses captured dated edges at observed boundaries only. Missing edges and current topology remain unknown. Reachability does not establish actual impact. Evidence
- **conditional\_advice** Closing the observed count shortfall is a conditional scenario. No recovered record count or future completeness is verified. Evidence
- **evidence\_supported** Zero observed quality violations describe only the captured rules and populations. They establish neither future quality nor coverage of newly admitted records. Evidence

## Observed populations

| Population | Component | Input basis | Inputs | Output basis | Outputs | Shortfall | Output/input |
|---|---|---|---|---|---|---|---|

Populations remain separate. Count gaps leave event eligibility and recoverability unresolved.

## Conditional improvement and change reach


## Proposed intervention

**Model-proposed advice** Reduce actual producer usage to at most the required ceiling for concurrent\_streams at queue/burst-dispatcher. Predicate at\_most, authoritative requirement 8, observed violating value 16. The proposed actual value is 8. Preserve the authoritative requirement and unrelated guards. Review the current full source before implementation. This proposal is not\_applied.

Model rationale A minimal edit that caps \`concurrent\_streams\` at the required maximum directly addresses the bound precondition failure without altering unrelated guards or permissions. This satisfies the authoritative requirement while preserving existing behavior elsewhere.

- Target queue/burst-dispatcher · captured version a885b6359cb3eb06b82b16ce080eabdfb27c72f7465dc34ce36272ff192d2173

## Risks and prerequisites

- **compatibility** A target change can alter a downstream consumer's assumptions. Consequence Dependent outputs may become incompatible or inconsistent. Prerequisite Review the reachable consumer contracts against the exact proposed change. Severity unknown. Likelihood unknown.
- **disruption** Changing the target may interrupt processing during transition. Consequence In-flight windows may fail or remain partially processed. Prerequisite Identify the change boundary and verify handling of in-flight work before implementation. Severity unknown. Likelihood unknown.
- **irreversibility** Reverting code or configuration does not undo emitted data or side effects. Consequence Previously emitted records may require a separate restoration plan. Prerequisite Identify a recoverable preimage and data restoration prerequisites before any change. Severity unknown. Likelihood unknown.
- **resources** Additional output or changed capacity settings may increase resource use. Consequence Processing, memory or storage headroom may be exhausted. Prerequisite Measure the matched-window volume and available headroom before choosing an operating limit. Severity unknown. Likelihood unknown.
- **unverified\_assumption** The only violation affecting the observed failure is the \`concurrent\_streams\` ceiling; other predicates remain satisfied \(e.g., \`keystore\_authorized\` is true\).
- **unverified\_assumption** No other hidden configuration overrides conflict with the proposed value.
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

### check-1 · post_change

Observable Captured rate\_limit precondition rl\_cur. Population im\_cur.
Baseline True. Current False.
Acceptance Repeat the captured check with identical typed semantics. Expected value is True. Confirm its requirement remains authoritative and execution succeeds without bypassing the check.
Threshold basis captured_requirement. Executability requires_new_observation. Result not_executed.
Failure Typed observed value differs from the requirement or processing still fails.
Prerequisites Confirm the captured requirement is still valid.
Evidence telemetry.json\#/checks/1

### check-2 · post_change

Observable Captured permission precondition pm\_cur. Population im\_cur.
Baseline True. Current True.
Acceptance Repeat the captured check with identical typed semantics. Expected value is True. Confirm its requirement remains authoritative and execution succeeds without bypassing the check.
Threshold basis captured_requirement. Executability requires_new_observation. Result not_executed.
Failure Typed observed value differs from the requirement or processing still fails.
Prerequisites Confirm the captured requirement is still valid.
Evidence telemetry.json\#/checks/2

### consumer-safety · regression

Observable Consumer contract, duplicate keys and event ordering. Population Changed target and captured reachable consumers, with unaffected control windows.
Baseline None. Current None.
Acceptance Compare schema/type checks, unique event keys, ordering and resource headroom before/after on matched windows. Include newly admitted records and an unaffected control. Set explicit tolerances with the owner before implementation.
Threshold basis engineering_suggestion. Executability requires_information. Result not_executed.
Failure Any agreed tolerance is exceeded or a reachable consumer is unobserved.
Prerequisites Obtain consumer contracts, resource limits and owner-approved tolerances.
Evidence

## Rollback assessment

Classification **conceptual_requires_information**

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

- **model\_proposed** Review the full producer source for a minimal edit that satisfies every unchanged authoritative requirement and preserves unrelated guards. No specific replacement code is established by this proposal.
  - Conditional benefit The proposed benefit remains unverified and requires a matched comparison.
  - Trade-offs May leave the original cause unresolved or shift inconsistency downstream.
  - Prerequisites Confirm business policy, consumer contracts and a recoverable pre-change state.
- **model\_proposed** Defer the intervention and request the missing source or recovery evidence. Preserve all authoritative requirements and current human approval controls.
  - Conditional benefit The proposed benefit remains unverified and requires a matched comparison.
  - Trade-offs May leave the original cause unresolved or shift inconsistency downstream.
  - Prerequisites Confirm business policy, consumer contracts and a recoverable pre-change state.
- **conditional\_advice** Defer the intervention while obtaining missing policy, source and recovery evidence.
  - Conditional benefit Avoids changing populations under unresolved eligibility and restoration assumptions.
  - Trade-offs The observed incident may persist while evidence is obtained.
  - Prerequisites Responsible owner decides whether the observed incident permits deferral.

## Review conditions and unresolved questions

- ` boundary:not_applied ` Endorsement records a review decision. Every package and decision stays not\_applied. Acknowledgment means understood, with resolution still pending.
- ` prerequisite:model_assumption_0 ` The only violation affecting the observed failure is the \`concurrent\_streams\` ceiling; other predicates remain satisfied \(e.g., \`keystore\_authorized\` is true\). Acknowledgment means understood, with resolution still pending.
- ` prerequisite:model_assumption_1 ` No other hidden configuration overrides conflict with the proposed value. Acknowledgment means understood, with resolution still pending.
- ` prerequisite:business_policy ` Authoritative business eligibility for the proposed population is unestablished. A count ratio or output minimum does not establish which records should be included. Acknowledgment means understood, with resolution still pending.
- ` prerequisite:current_state ` Captured observations do not establish the current deployed state or artifact recoverability. Acknowledgment means understood, with resolution still pending.
- ` prerequisite:complete_source ` The complete source/query and exact editable source file are unavailable for at least one target. A captured diff is not a complete query. Acknowledgment means understood, with resolution still pending.
- ` risk:compatibility ` A target change can alter a downstream consumer's assumptions. Required review. Review the reachable consumer contracts against the exact proposed change. Acknowledgment means understood, with resolution still pending.
- ` risk:disruption ` Changing the target may interrupt processing during transition. Required review. Identify the change boundary and verify handling of in-flight work before implementation. Acknowledgment means understood, with resolution still pending.
- ` risk:irreversibility ` Reverting code or configuration does not undo emitted data or side effects. Required review. Identify a recoverable preimage and data restoration prerequisites before any change. Acknowledgment means understood, with resolution still pending.
- ` risk:resources ` Additional output or changed capacity settings may increase resource use. Required review. Measure the matched-window volume and available headroom before choosing an operating limit. Acknowledgment means understood, with resolution still pending.
- ` validation:preconditions ` Future validation is unexecuted. Responsible engineer confirms authoritative eligibility policy, complete source and recoverable pre-change artifact with a matched event sample. Acknowledgment means understood, with resolution still pending.
- ` validation:check-1 ` Future validation is unexecuted. Repeat the captured check with identical typed semantics. Expected value is True. Confirm its requirement remains authoritative and execution succeeds without bypassing the check. Acknowledgment means understood, with resolution still pending.
- ` validation:check-2 ` Future validation is unexecuted. Repeat the captured check with identical typed semantics. Expected value is True. Confirm its requirement remains authoritative and execution succeeds without bypassing the check. Acknowledgment means understood, with resolution still pending.
- ` validation:consumer-safety ` Future validation is unexecuted. Compare schema/type checks, unique event keys, ordering and resource headroom before/after on matched windows. Include newly admitted records and an unaffected control. Set explicit tolerances with the owner before implementation. Acknowledgment means understood, with resolution still pending.
- ` rollback:recoverability ` Rollback classification is conceptual\_requires\_information. Confirm available contents, restoration prerequisites and residual data risks. Acknowledgment means understood, with resolution still pending.
- ` readiness:conditional ` Conditional engineering readiness persists after endorsement. Acknowledgment leaves evidence and safety prerequisites unresolved. Acknowledgment means understood, with resolution still pending.
- ` unknown:model_assumption_0 ` The only violation affecting the observed failure is the \`concurrent\_streams\` ceiling; other predicates remain satisfied \(e.g., \`keystore\_authorized\` is true\). Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:model_assumption_1 ` No other hidden configuration overrides conflict with the proposed value. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:business_policy ` Authoritative business eligibility for the proposed population is unestablished. A count ratio or output minimum does not establish which records should be included. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:current_state ` Captured observations do not establish the current deployed state or artifact recoverability. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:complete_source ` The complete source/query and exact editable source file are unavailable for at least one target. A captured diff is not a complete query. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` rollback:recoverability ` Which exact rollback contents are recoverable, and which emitted data requires reconciliation? Required evidence Identified pre-change contents, verified availability, restoration prerequisites and a reviewed recovery procedure.

## Competing hypotheses and limitations

- Historical/model-proposed hypothesis \{'status': 'unverified\_model\_alternative\_reference', 'reference': 'telemetry.json\#/checks/2'\}
- Owner-supplied provenance is unverified independently.
- Only instrumented bound precondition failures are qualified.
- Arbitrary code behavior and deeper root causes require more evidence.
- Cloud-export telemetry does not establish direct cloud integration.
- Confidence is an uncalibrated host evidence-strength heuristic.
- Read-only advisory analysis ends at human review. No changes applied.
- Evidence limited to recorded telemetry and requirements; no external logs consulted.
- evidence\_verified
- Snapshot paths identify captured inputs, not live repository paths.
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

- origin imported
- investigation\_id 8a8e4317-7c8d-4906-bd89-df50c753f89a
- verification\_id 8a8e4317-7c8d-4906-bd89-df50c753f89a
- verification\_sha256 1f79b93f107e14327d8d1bafc05dd60a258682c8ed967ca8258bcb9abc8e9095
- source\_sha256 a885b6359cb3eb06b82b16ce080eabdfb27c72f7465dc34ce36272ff192d2173
- source\_version a885b6359cb3eb06b82b16ce080eabdfb27c72f7465dc34ce36272ff192d2173
- context\_sha256 af54eaf2f39919a168a1b8721054118c7ce2673ce523e80e8ff22161c88e2252
- source\_policy \{'version': 'imported-investigation-v2', 'causal\_sha256': '571f18929ac616245f8a99e5c025a68f448fc719cfb1ebac1c794e0d7e00cdf9', 'source\_sha256': '901550ea2f41387fe1925a03e0d1008dfe96360774e29850a8bb344d71df38bf', 'masking\_sha256': 'c14523dead5646b8012256c871d92354aed9e7039db5da53dde982dbbddd42c1', 'runtime\_sha256': '188d1de77794c55f76a36e6a308d3683cc2ad6e2792cafbb7dc5085d7f00e993', 'scoring\_sha256': '4cb3bcc7cb7ff11dac0d74c932d5e2d5f66976af09e3baeebfe087e1f3fc70b7', 'verifier\_sha256': 'c05464d295ca2c5202a50817b55619aff91f3007732912b2050c3f396edb5895', 'admission\_sha256': 'f6b63e71212a634b7cffd08c0e6ba929024b6689a5322c7da2317c2f67ac5e90', 'mechanism\_sha256': '71713dcc3ceb2903636d7b37d5427a2e60235fb5993258f3a811084ece884b98', 'redaction\_sha256': '5526e3244474c9bd9cb61fc3319ee0646440483fa4865e5066ecd2f6fd93bf20', 'diagnostic\_sha256': 'a65608e789940747c7382895d48e7270f4b7efc881a43ef36d5ddab0ffc8d7a1', 'inspection\_sha256': '467d4bbe436edd866ad804b3ad11c521f2204ea0c8d144180d0ada4646164bba', 'api\_admission\_sha256': '6ba825ad1f08f1a07fa2506e74a0f0b462632eb136bf219931a1613a6e23074e'\}
- policy\_version engineering-approval-package-1
- recommendation\_id c2a3162e-025b-44ae-bba2-99465356abef
- recommendation\_sha256 14d65f075fb1e775852d4e902c8123918419f5d434343591dad518dd4dee10af
- assessment\_id 3d01d239-7bec-44c6-976d-ca32d595f54b
- assessment\_sha256 f7d0c2ac59a66cceb4efdd95e2cd1fd61a71a197dfe7eeaf56f56535637f1bd4
- assessment\_policy\_version engineering-assessment-1
- capture\_sha256 a885b6359cb3eb06b82b16ce080eabdfb27c72f7465dc34ce36272ff192d2173
- attribution\_sha256 ad519af7a3a514499015b9b55f048ca9f62a0da27635ac13371efedb209fb71f
- Evidence ` observations.json#/facts/1 ` · imported · captures observations.json\#/facts/1 · SHA-256 `0af1e8292845c8880bc087490022c52e29d8eeef18f417875b1b1db33c2c3363`
- Evidence ` observations.json#/facts/2 ` · imported · captures observations.json\#/facts/2 · SHA-256 `2aad0c04c621c65ca9473968cfc9bf1810f0bafc194fd4c66c598f33ac7fa397`
- Evidence ` requirements.json#/facts/1 ` · imported · captures requirements.json\#/facts/1 · SHA-256 `f36fa2b35e757c8f635fdc4c5d0944ae4a0f71b16cdbe13b01160fa113cad46f`
- Evidence ` requirements.json#/facts/2 ` · imported · captures requirements.json\#/facts/2 · SHA-256 `cf67c5f52318754567645f53502c5cdb8ffd82afaf0f43e1ca30965b613a41b1`
- Evidence ` telemetry.json#/checks/1 ` · imported · captures telemetry.json\#/checks/1 · SHA-256 `82cf7d0d8b054301ee956f6ea863f4cc5328650fd987976086ccd9d8b106e725`
- Evidence ` telemetry.json#/checks/2 ` · imported · captures telemetry.json\#/checks/2 · SHA-256 `e87cdb9484bfa05772add8a753249b24f1dfdde53538e1e9e43510708c63e593`

## Actual provider attribution

| Stage | Provider/model | Mode | Operation | Status | Total tokens | Cost USD/source | Request |
|---|---|---|---|---|---|---|---|
| rca | groq/openai/gpt-oss-120b | live | generate | ok | 1905 | 0.000000/free\_tier | 2d43294e-d0aa-4b88-90eb-eb544abcfd8b |
| rca | groq/openai/gpt-oss-120b | live | generate | ok | 1903 | 0.000000/free\_tier | 24ebc10d-ee9f-44c0-ba56-81d5f9d74c42 |
| recommendation | groq/openai/gpt-oss-120b | live | generate | ok | 3616 | 0.000000/free\_tier | 6c32ad13-eb5d-4ada-be80-631b2968a1d4 |

## Append-only decision history


Currentness limitations
