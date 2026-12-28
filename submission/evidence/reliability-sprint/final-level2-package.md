# Final genuine hosted Level 2 qualification

Genuine hosted public-sample development workflow. Gemini RCA on 28 December before Pacific reset, Groq recommendation after reset. No independent evaluation credit.

UUIDs consistently pseudonymized; credential/account/session fields removed. Original package SHA identifies private canonical package, not these projected bytes.

# CUSTODIAN engineering approval package

Package `ref-0008` · revision 1
Package SHA-256 `f03daf208fb9413d018ee0609066a84b9a333e0915db9f2d8dea09811b07baa3`

Engineering readiness **conditional**
Effective review **pending**
Current package **True** · status **not_applied**

Human review requires resolution of the listed policy, source, current-state and recovery prerequisites.

## Incident and selected RCA

Recent processing windows produced no downstream output
Selected outcome diagnosed. Original investigation state diagnosed.
Components warehouse/loader
Abnormal signal \{'cutoff\_at': '2026-12-22T08:03:00\+00:00', 'description': 'Recent processing windows produced no downstream output'\}
Selected RCA \{'key': 'candidate\_0', 'expected': 3, 'observed': 1, 'attribute': 'replica\_quorum', 'component': 'warehouse/loader', 'mechanism': 'bound\_precondition\_failure', 'predicate': 'equal', 'check\_kind': 'configuration', 'effective\_at': '2026-12-22T07:59:00\+00:00', 'evidence\_ref': 'records.json\#/checks/1', 'check\_expected': 3, 'check\_observed': 1, 'source\_authority': 'read\_only\_snapshot', 'source\_effective\_at': '2026-12-22T07:59:00\+00:00', 'observed\_failure\_component': 'warehouse/loader'\}
Additional supported causes \[\]
Diagnosis scope trigger\_only
Unresolved anomalies \[\]
Confidence score 100, kind uncalibrated\_heuristic, band None.
Calibration remains unestablished.

## Evidence-grounded summary

- **evidence\_supported** Selected host verification outcome is diagnosed. Evidence observations.json\#/facts/1, observations.json\#/facts/2, records.json\#/checks/1, records.json\#/checks/2, requirements.json\#/facts/1, requirements.json\#/facts/2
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

**Model-proposed advice** Set the actual producer value to the required value for replica\_quorum at warehouse/loader. Predicate equal, authoritative requirement 3, observed violating value 1. The proposed actual value is 3. Preserve the authoritative requirement and unrelated guards. Review the current full source before implementation. This proposal is not\_applied.

Model rationale Setting the actual producer value for replica\_quorum to the required value \(3\) directly resolves the verified bound\_precondition\_failure while preserving all other authoritative requirements and guards. The change is minimal, targets the verified cause, and can be reviewed before application.

- Target warehouse/loader · captured version c0187128269c540efde06170db9130e4ed77ecf9c9082d9571d596fe0eb230e1

## Risks and prerequisites

- **compatibility** A target change can alter a downstream consumer's assumptions. Consequence Dependent outputs may become incompatible or inconsistent. Prerequisite Review the reachable consumer contracts against the exact proposed change. Severity unknown. Likelihood unknown.
- **disruption** Changing the target may interrupt processing during transition. Consequence In-flight windows may fail or remain partially processed. Prerequisite Identify the change boundary and verify handling of in-flight work before implementation. Severity unknown. Likelihood unknown.
- **irreversibility** Reverting code or configuration does not undo emitted data or side effects. Consequence Previously emitted records may require a separate restoration plan. Prerequisite Identify a recoverable preimage and data restoration prerequisites before any change. Severity unknown. Likelihood unknown.
- **resources** Additional output or changed capacity settings may increase resource use. Consequence Processing, memory or storage headroom may be exhausted. Prerequisite Measure the matched-window volume and available headroom before choosing an operating limit. Severity unknown. Likelihood unknown.
- **unverified\_assumption** The required replica\_quorum value of 3 is safe for the current cluster capacity
- **unverified\_assumption** No other configuration constraints conflict with increasing replica\_quorum
- **missing\_evidence** Full source of warehouse/loader configuration file to locate replica\_quorum setting
- **missing\_evidence** Exact path or key name for the replica\_quorum parameter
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

Observable Captured configuration precondition c2. Population r2.
Baseline 3. Current 1.
Acceptance Repeat the captured check with identical typed semantics. Expected value is 3. Confirm its requirement remains authoritative and execution succeeds without bypassing the check.
Threshold basis captured_requirement. Executability requires_new_observation. Result not_executed.
Failure Typed observed value differs from the requirement or processing still fails.
Prerequisites Confirm the captured requirement is still valid.
Evidence records.json\#/checks/1

### check-2 · post_change

Observable Captured availability precondition c3. Population r2.
Baseline True. Current True.
Acceptance Repeat the captured check with identical typed semantics. Expected value is True. Confirm its requirement remains authoritative and execution succeeds without bypassing the check.
Threshold basis captured_requirement. Executability requires_new_observation. Result not_executed.
Failure Typed observed value differs from the requirement or processing still fails.
Prerequisites Confirm the captured requirement is still valid.
Evidence records.json\#/checks/2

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
- **conditional\_advice** Defer the intervention while obtaining missing policy, source and recovery evidence.
  - Conditional benefit Avoids changing populations under unresolved eligibility and restoration assumptions.
  - Trade-offs The observed incident may persist while evidence is obtained.
  - Prerequisites Responsible owner decides whether the observed incident permits deferral.

## Review conditions and unresolved questions

- ` boundary:not_applied ` Endorsement records a review decision. Every package and decision stays not\_applied. Acknowledgment means understood, with resolution still pending.
- ` prerequisite:model_assumption_0 ` The required replica\_quorum value of 3 is safe for the current cluster capacity Acknowledgment means understood, with resolution still pending.
- ` prerequisite:model_assumption_1 ` No other configuration constraints conflict with increasing replica\_quorum Acknowledgment means understood, with resolution still pending.
- ` prerequisite:model_missing_0 ` Full source of warehouse/loader configuration file to locate replica\_quorum setting Acknowledgment means understood, with resolution still pending.
- ` prerequisite:model_missing_1 ` Exact path or key name for the replica\_quorum parameter Acknowledgment means understood, with resolution still pending.
- ` prerequisite:business_policy ` Authoritative business eligibility for the proposed population is unestablished. A count ratio or output minimum does not establish which records should be included. Acknowledgment means understood, with resolution still pending.
- ` prerequisite:current_state ` Captured observations do not establish the current deployed state or artifact recoverability. Acknowledgment means understood, with resolution still pending.
- ` prerequisite:complete_source ` The complete source/query and exact editable source file are unavailable for at least one target. A captured diff is not a complete query. Acknowledgment means understood, with resolution still pending.
- ` risk:compatibility ` A target change can alter a downstream consumer's assumptions. Required review. Review the reachable consumer contracts against the exact proposed change. Acknowledgment means understood, with resolution still pending.
- ` risk:disruption ` Changing the target may interrupt processing during transition. Required review. Identify the change boundary and verify handling of in-flight work before implementation. Acknowledgment means understood, with resolution still pending.
- ` risk:irreversibility ` Reverting code or configuration does not undo emitted data or side effects. Required review. Identify a recoverable preimage and data restoration prerequisites before any change. Acknowledgment means understood, with resolution still pending.
- ` risk:resources ` Additional output or changed capacity settings may increase resource use. Required review. Measure the matched-window volume and available headroom before choosing an operating limit. Acknowledgment means understood, with resolution still pending.
- ` validation:preconditions ` Future validation is unexecuted. Responsible engineer confirms authoritative eligibility policy, complete source and recoverable pre-change artifact with a matched event sample. Acknowledgment means understood, with resolution still pending.
- ` validation:check-1 ` Future validation is unexecuted. Repeat the captured check with identical typed semantics. Expected value is 3. Confirm its requirement remains authoritative and execution succeeds without bypassing the check. Acknowledgment means understood, with resolution still pending.
- ` validation:check-2 ` Future validation is unexecuted. Repeat the captured check with identical typed semantics. Expected value is True. Confirm its requirement remains authoritative and execution succeeds without bypassing the check. Acknowledgment means understood, with resolution still pending.
- ` validation:consumer-safety ` Future validation is unexecuted. Compare schema/type checks, unique event keys, ordering and resource headroom before/after on matched windows. Include newly admitted records and an unaffected control. Set explicit tolerances with the owner before implementation. Acknowledgment means understood, with resolution still pending.
- ` rollback:recoverability ` Rollback classification is conceptual\_requires\_information. Confirm available contents, restoration prerequisites and residual data risks. Acknowledgment means understood, with resolution still pending.
- ` readiness:conditional ` Conditional engineering readiness persists after endorsement. Acknowledgment leaves evidence and safety prerequisites unresolved. Acknowledgment means understood, with resolution still pending.
- ` unknown:model_assumption_0 ` The required replica\_quorum value of 3 is safe for the current cluster capacity Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:model_assumption_1 ` No other configuration constraints conflict with increasing replica\_quorum Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:model_missing_0 ` Full source of warehouse/loader configuration file to locate replica\_quorum setting Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:model_missing_1 ` Exact path or key name for the replica\_quorum parameter Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:business_policy ` Authoritative business eligibility for the proposed population is unestablished. A count ratio or output minimum does not establish which records should be included. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:current_state ` Captured observations do not establish the current deployed state or artifact recoverability. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` unknown:complete_source ` The complete source/query and exact editable source file are unavailable for at least one target. A captured diff is not a complete query. Required evidence Obtain the missing artifact or authoritative requirement from its responsible owner and bind it to a new assessed revision.
- ` rollback:recoverability ` Which exact rollback contents are recoverable, and which emitted data requires reconciliation? Required evidence Identified pre-change contents, verified availability, restoration prerequisites and a reviewed recovery procedure.

## Competing hypotheses and limitations

- Historical/model-proposed hypothesis \{'status': 'unverified\_model\_alternative\_reference', 'reference': 'records.json\#/checks/2'\}
- Owner-supplied provenance is unverified independently.
- Only instrumented bound precondition failures are qualified.
- Arbitrary code behavior and deeper root causes require more evidence.
- Cloud-export telemetry does not establish direct cloud integration.
- Confidence is an uncalibrated host evidence-strength heuristic.
- Read-only advisory analysis ends at human review. No changes applied.
- Captured observations do not include why the replica\_quorum configuration changed between r1 and r2.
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
- investigation\_id ref-0006
- verification\_id ref-0006
- verification\_sha256 b397876aa549f964ee104a00c6285df8aa3e459e916d42c97829b4dd35cd3078
- source\_sha256 c0187128269c540efde06170db9130e4ed77ecf9c9082d9571d596fe0eb230e1
- source\_version c0187128269c540efde06170db9130e4ed77ecf9c9082d9571d596fe0eb230e1
- context\_sha256 9bd3eb636847be408d25766549310c014d65e2332038de1215ea3fe88fae5776
- source\_policy \{'version': 'imported-investigation-v2', 'causal\_sha256': '571f18929ac616245f8a99e5c025a68f448fc719cfb1ebac1c794e0d7e00cdf9', 'source\_sha256': '901550ea2f41387fe1925a03e0d1008dfe96360774e29850a8bb344d71df38bf', 'masking\_sha256': 'c14523dead5646b8012256c871d92354aed9e7039db5da53dde982dbbddd42c1', 'runtime\_sha256': '6d12340c1a6d4d3c9649cfbac03511591e53f58cb5f31cd3dc8e644c32ce9efe', 'scoring\_sha256': '4cb3bcc7cb7ff11dac0d74c932d5e2d5f66976af09e3baeebfe087e1f3fc70b7', 'verifier\_sha256': 'c05464d295ca2c5202a50817b55619aff91f3007732912b2050c3f396edb5895', 'admission\_sha256': '4ce4433e2384224718f04ce7c0c6b57375df3bf84da56217f21b525a49e1474d', 'mechanism\_sha256': '71713dcc3ceb2903636d7b37d5427a2e60235fb5993258f3a811084ece884b98', 'redaction\_sha256': '5526e3244474c9bd9cb61fc3319ee0646440483fa4865e5066ecd2f6fd93bf20', 'diagnostic\_sha256': '798c2b2430c4dbb8539fabdeff2f804a6268a17d739f3e57beda4aad811beeb9', 'inspection\_sha256': '467d4bbe436edd866ad804b3ad11c521f2204ea0c8d144180d0ada4646164bba', 'api\_admission\_sha256': 'e6f1c13020a7d96c69cd14ce850ebfce5844ea5cfb1fb6d85e3cd2407ef1b080'\}
- policy\_version engineering-approval-package-1
- recommendation\_id ref-0009
- recommendation\_sha256 1b99cbc279a47f5b8075de600d4f5f91836e84c7f41be6a600b43fe298052fb5
- assessment\_id ref-0011
- assessment\_sha256 e4f497eb6bd65c5b7b8703bb4193586e6c90b9fa509ea3957fdc706d6b113e19
- assessment\_policy\_version engineering-assessment-1
- capture\_sha256 c0187128269c540efde06170db9130e4ed77ecf9c9082d9571d596fe0eb230e1
- attribution\_sha256 364db5531be17e27c78f3e005f9e3e4a65f1f1df22b5bbe22f7edd155c585478
- Evidence ` observations.json#/facts/1 ` · imported · captures observations.json\#/facts/1 · SHA-256 `f758f3a35c968ffcf17f40e9bff02d9c52d7a1f76cbe4475934fc67f4e6c93e2`
- Evidence ` observations.json#/facts/2 ` · imported · captures observations.json\#/facts/2 · SHA-256 `320fc0d37860f459dd2489148d3067e4a5213b987cddedd4ce8b050322966b2c`
- Evidence ` records.json#/checks/1 ` · imported · captures records.json\#/checks/1 · SHA-256 `93a150118ab3ec1278dac2552d7cdff56ce5ef708776be127ffcf56ae15b953b`
- Evidence ` records.json#/checks/2 ` · imported · captures records.json\#/checks/2 · SHA-256 `7fbb11f59180027c3ffc75a6bf0b1746db9d3555da2acda7a60aceb3dd02a02f`
- Evidence ` requirements.json#/facts/1 ` · imported · captures requirements.json\#/facts/1 · SHA-256 `b185c7d39741778110f4cdec6555db57c3fb896281f7554850368cf32f30269e`
- Evidence ` requirements.json#/facts/2 ` · imported · captures requirements.json\#/facts/2 · SHA-256 `3af2b03e63780daf5754d0f70f026970ef61d5f3e0e188bce0790e397ba461f4`

## Actual provider attribution

| Stage | Provider/model | Mode | Operation | Status | Total tokens | Cost USD/source | Request |
|---|---|---|---|---|---|---|---|
| rca | gemini/gemini-helium | live | generate | error | None | None/unknown | ref-0004 |
| rca | gemini/gemini-helium | live | generate | ok | 1806 | 0.000000/free\_tier | ref-0007 |
| recommendation | groq/openai/gpt-oss-120b | live | generate | ok | 4438 | 0.000000/free\_tier | ref-0003 |
| recommendation | groq/openai/gpt-oss-120b | live | generate | ok | 4423 | 0.000000/free\_tier | ref-0005 |

## Append-only decision history


Currentness limitations


[Projected RCA, recommendation, assessment, package and trace](final-level2-qualification.json)
