# CUSTODIAN engineering approval package

Package `ee683889-a727-4582-b737-7022d7740055` · revision 1
Package SHA-256 `b97fdeb5e9d065d8ad2eaef89a9448e44099ea3018005f1f65014481900ece47`

Engineering readiness **further\_investigation**
Effective review **pending**
Current package **True** · status **not_applied**

The source or recommendation is inconclusive, abstained, rejected, provider-failed or otherwise lacks an eligible intervention.

## Incident and selected RCA

tracking\_mart completeness\_ratio degradation
Selected outcome diagnosed. Original investigation state diagnosed.
Components normalize\_transform, tracking\_mart
Abnormal signal \{'baseline': 1, 'observed': 0.666666666666667, 'severity': 'medium', 'threshold': 4, 'window\_end': '2026-12-24T13:56:00\+00:00', 'metric\_name': 'completeness\_ratio', 'reason\_code': 'persistent', 'component\_id': 'tracking\_mart', 'window\_start': '2026-12-24T13:55:00\+00:00', 'classification': 'real\_incident'\}
Selected RCA \{'claim\_ids': \['0e3d4e06-306c-431b-b9ac-efe48264eea1', 'c41b1ddf-b09a-45f8-880b-7f9df01f9200', '3d9ebe3c-e803-4cb9-85f3-68880a310f8f', 'b1e4cb8d-34ac-4b5d-88cd-ff21e59d2c12', 'd9cedc1c-e56f-4b9e-b8a8-ea6e6783dacc'\], 'statement': 'normalize\_transform has observed support for filtering. Causal explanation is inferred.', 'component\_id': 'normalize\_transform', 'mechanism\_code': 'filtering'\}
Confidence score 100, kind heuristic, band high.
Host-qualified evidence-strength heuristic. Statistical calibration is unestablished.

## Evidence-grounded summary

- **evidence\_supported** Selected host verification outcome is diagnosed. Evidence native:change:3927966c7dcf638eb612fc951fc4c15ca4456dd8e780c593177be2ad197a854b, native:count:4a719b4e228fc17b2b0f9438b8433d0f3539127649b398012b65948372064818, native:count:82a83500b3b975b66aa413efe1156e7948a3f57e733196043ed10890dce5a2c8, native:count:d899a0efe6962bbed78a1fa7d399b7073141aae93f77e90714eb088b940ff987, native:edge:2f296f88f5247692c27ad5cef68ebdfeb46251f28af2192cf549b7e229b35108, native:edge:916ebec028f1dae16b7485f22d67560ffad7666e378adb849a3d1f333e19c19d, native:edge:c8cebcebcc536cfe4f0d0f56c53eb4cb7bda30dcad86502d47397d656cc8d39e, native:metric:0dd3a770811cb7ecd17fb7788d0c3a0759d5123174d6d41c41b8bac7cb49db6d, native:metric:12421a54b34d37aebea15fd222ee68c3617699df27b7568153cfa304cf45e67f, native:metric:1b48f14cef4861ce901c82402047038c3dca6162d44acd7b2abde2a3bc5928de, native:quality:06f972c51c93f23c328342a4e0f59d2cf6d50a31cb3a810e5916abb92fb3bbc4, native:quality:5915280898b15f7ae6efc0258d3971b05032e05e875120c91e8326ca9457b6f2, native:quality:d9deb1852072def8838aacd15b22ff3d9d4c51b441e5dc2044bb4bfd74595797, native:run:1b81c8e4be3cd2144e19ab3c772346c6295d6ba85bca3d858c313994d44c05a2, native:run:347787ba07d72285abeae3efddb10d63408071427ac05bb93e52d052a4d14221, native:run:46e9ccc383b28c3711dcd05601df7efac9ce8ca94c8adcf07e0225fbc10f1f20
- **host\_calculation** Population 0158f6b1-b423-51b6-8683-2d8619fc4a08 has 30 accepted inputs and 20 distinct\_emitted outputs, with shortfall 10. This population remains separate from all other windows and stages. Evidence native:count:4a719b4e228fc17b2b0f9438b8433d0f3539127649b398012b65948372064818, native:operational:observed\_populations/0
- **host\_calculation** Population 1128e666-1704-5b9d-8a72-a0d714374f5b has 30 accepted inputs and 30 distinct\_emitted outputs, with shortfall 0. This population remains separate from all other windows and stages. Evidence native:count:d899a0efe6962bbed78a1fa7d399b7073141aae93f77e90714eb088b940ff987, native:run:347787ba07d72285abeae3efddb10d63408071427ac05bb93e52d052a4d14221
- **host\_calculation** Population 2211271f-a5ea-5f6b-9414-6ce7c7ee27ea has 30 accepted inputs and 20 distinct\_emitted outputs, with shortfall 10. This population remains separate from all other windows and stages. Evidence native:count:82a83500b3b975b66aa413efe1156e7948a3f57e733196043ed10890dce5a2c8, native:run:46e9ccc383b28c3711dcd05601df7efac9ce8ca94c8adcf07e0225fbc10f1f20
- **host\_calculation** Counts and ratios are per captured population. Stages and windows are never summed. An input/output gap does not identify event membership or recoverable records. Accepted inputs can include previously emitted or duplicate records. Native output arithmetic uses captured distinct emitted event counts, never an unlabelled downstream count that may have shipment grain. Evidence native:count:4a719b4e228fc17b2b0f9438b8433d0f3539127649b398012b65948372064818, native:operational:observed\_populations/0, native:count:d899a0efe6962bbed78a1fa7d399b7073141aae93f77e90714eb088b940ff987, native:run:347787ba07d72285abeae3efddb10d63408071427ac05bb93e52d052a4d14221, native:count:82a83500b3b975b66aa413efe1156e7948a3f57e733196043ed10890dce5a2c8, native:run:46e9ccc383b28c3711dcd05601df7efac9ce8ca94c8adcf07e0225fbc10f1f20
- **evidence\_supported** Reachability uses captured dated edges at observed boundaries only. Missing edges and current topology remain unknown. Reachability does not establish actual impact. Evidence
- **observed** Captured change fragment for normalize\_transform. WHERE r.payload-&gt;&gt;'status' &lt;&gt; 'delivered' Evidence native:change:3927966c7dcf638eb612fc951fc4c15ca4456dd8e780c593177be2ad197a854b

## Observed populations

| Population | Component | Input basis | Inputs | Output basis | Outputs | Shortfall | Output/input |
|---|---|---|---|---|---|---|---|
| 0158f6b1-b423-51b6-8683-2d8619fc4a08 | normalize\_transform | accepted | 30 | distinct_emitted | 20 | 10 | 66.67% |
| 1128e666-1704-5b9d-8a72-a0d714374f5b | normalize\_transform | accepted | 30 | distinct_emitted | 30 | 0 | 100.00% |
| 2211271f-a5ea-5f6b-9414-6ce7c7ee27ea | normalize\_transform | accepted | 30 | distinct_emitted | 20 | 10 | 66.67% |
Observed completeness\_ratio at tracking\_mart. current 66.67%, baseline 100.00%, deviation -33.33 percentage points. Current population 2211271f-a5ea-5f6b-9414-6ce7c7ee27ea, comparison 1128e666-1704-5b9d-8a72-a0d714374f5b.
Observed completeness\_ratio at tracking\_mart. current 66.67%, baseline 100.00%, deviation -33.33 percentage points. Current population 0158f6b1-b423-51b6-8683-2d8619fc4a08, comparison 1128e666-1704-5b9d-8a72-a0d714374f5b.

Populations remain separate. Count gaps leave event eligibility and recoverability unresolved.

## Conditional improvement and change reach


## Proposed intervention

The assessed outcome requires review without a remediation proposal.

## Risks and prerequisites


## Validation plan

## Rollback assessment

Classification **not_applicable**


Rollback trigger No intervention is supported by this recommendation state.

## Alternatives


## Review conditions and unresolved questions

- ` boundary:not_applied ` Endorsement records a review decision. Every package and decision stays not\_applied. Acknowledgment means understood, with resolution still pending.

## Competing hypotheses and limitations

- Selected causal step \{'status': 'inferred', 'relation': 'observed\_effect', 'claim\_ids': \['ada56d9c-97d6-5d43-8282-1dc4f8b1631e'\], 'to\_component': 'tracking\_mart', 'from\_component': 'normalize\_transform'\}
- Historical/model-proposed hypothesis \{'status': 'contradicted', 'statement': 'Complete matched controls contradict contract\_mismatch at contract\_validate.', 'support\_ids': \[\], 'hypothesis\_id': 'bcf659b3-aadf-5c46-8ef2-caed6f6b9dab', 'contradiction\_ids': \['d484005d-b883-5799-9447-08dec562594b', '8325eb03-db3f-5565-8002-0ec1e5868dd3'\]\}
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
- investigation\_id 5ea1c9e3-ee60-453a-af5e-0ec9b2eeb90f
- verification\_id a8644966-b529-4764-be36-1f048898bf59
- verification\_sha256 0ed644b75bfac66663176c4f80f57201a2660b3e81a825db2eab2609aaacb62b
- source\_sha256 da993ddc19a857fa9b1f4ebac1a6d573848d10199c8fbc5a0ef065e6e81a837a
- source\_version da993ddc19a857fa9b1f4ebac1a6d573848d10199c8fbc5a0ef065e6e81a837a
- context\_sha256 d180290a312ed26c46ce544e45711a691ff78ec95dc974745f62014ae555fef3
- source\_policy \{'verification': \{'scoring': \{'margin': 15, 'version': 'confidence-h2-v1', 'high\_band': 80, 'threshold': 70, 'medium\_band': 60, 'mechanism\_cap': 49, 'incomplete\_cap': 69, 'missing\_penalty': 15, 'temporal\_weight': 20, 'mechanism\_weight': 30, 'dependency\_weight': 15, 'alternative\_weight': 15, 'corroboration\_weight': 20, 'contradiction\_penalty': 25\}, 'version': 'evidence-verifier-v1', 'required': 'mechanism,time,directed\_path,effect,symptom,essential\_claims,negative\_controls,rival', 'integrity': 'canonical-v1', 'mechanisms': \{'other': 'unsupported mechanism', 'mapping': 'owner-issued versioned expected mapping, matched observed status counts, applied producer artifact and positive independently recomputed violations', 'filtering': 'applied bounded exclusion predicate, preceding applied artifact, matched unique eligible/output loss with complete duplicate reconciliation', 'throttling': 'unfiltered source request 429 count with a separately captured rate breach', 'duplication': 'positive matched duplicate rule and duplicate input count at the rule owner', 'demand\_change': 'unsupported without an independently bound demand observation', 'contract\_mismatch': 'positive matched violations at rule owner or typed source revision, stable expected contract, compatible prior population and observed incompatible rejected population', 'dependency\_failure': 'failed upstream run with observed downstream impact'\}, 'predicates': 'typed-v2', 'maximum\_hops': 3, 'maximum\_calls': 12, 'scoring\_sha256': '4cb3bcc7cb7ff11dac0d74c932d5e2d5f66976af09e3baeebfe087e1f3fc70b7', 'confidence\_kind': 'uncalibrated\_heuristic', 'partial\_absence': 'unverified', 'security\_sha256': 'c14523dead5646b8012256c871d92354aed9e7039db5da53dde982dbbddd42c1', 'redaction\_sha256': '5526e3244474c9bd9cb61fc3319ee0646440483fa4865e5066ecd2f6fd93bf20', 'exclusion\_pattern': "WHERE\\\\s\+\[a-zA-Z\_\]\[a-zA-Z0-9\_\]\*\\\\.payload\\\\s\*-&gt;&gt;\\\\s\*'\[a-zA-Z\_\]\[a-zA-Z0-9\_\]\*'\\\\s\*\(?:&lt;&gt;\|\!=\)\\\\s\*'\[^'\\\\n\]\{1,80\}'", 'signal\_arithmetic': 'detector\_json\_with\_postgres\_numeric\_projection', 'historical\_ambiguity': 'unverified', 'implementation\_sha256': \{'causal': 'b98f73a87f11c3428389a4ec6b6af4395260407f4a8be80bece233c2bd159b33', 'ledger': 'bb30c0c2ae90b12e7e961a65000a36db583fc9e9fb18c56868b83ed30580a0b0', 'report': '26f366e0331daf0e084b64a416cf34740be3d8d276d02b0b63c6a379cf96ff95', 'mapping': '92ba8f1cf21d22652e50aa4c4dd2ec19fea16a4d0a9c181d12affd1336849c60', 'contracts': '5bcfae08cb42d78fff20a1f2e5ecc110c438286c51ca72a5e89e964ea4404f6d', 'validator': '6727f691c5e5a2cef71f5cca5c0e55b82f0c8bfcde7079a2bcfe5471bbe99a37', 'confidence': '8bec35947952aa158f778104ffe7f335253a634942072e979dc37479063117eb'\}, 'maximum\_capture\_bytes': 8192, 'input\_contracts\_sha256': \{'tools': 'b56a725a970f425a070fd440c8499d3a64b02211a8ef9d9d29a0663bff2fdb2c', 'contracts': '037039d3e35cd2668701c95b6d024fac0fa536e4598566e985643b007c7fcafa', 'tool\_queries': '5a3154758aa22a19d609291dc9862ecd102323a2f25d62ce63dcf4ee28916248', 'tool\_contracts': '66ce3469f7e0f1e4b54d6a8413d576b5d3f8e38e76d282057845c1385f5497ea'\}, 'maximum\_snapshot\_bytes': 2000000\}, 'original\_snapshot\_sha256': '2b972f2c034f2dcd820caf0bd9b74a6c1db7d79707a0bb33062c77dca8f28531'\}
- policy\_version engineering-approval-package-1
- recommendation\_id 4f5a62d3-8bbb-4258-9c27-ca92d73c0023
- recommendation\_sha256 a627bc97bcc10a703bbdf559da62d4a8e038df91c107ca3ffb98a1df54c8a39b
- assessment\_id 8d95ee01-2357-4d3c-88f6-d3f4693305ff
- assessment\_sha256 4976e94990797cf51b60602be6fffc845a0e6784a3d84075f9350a3e987f443a
- assessment\_policy\_version engineering-assessment-1
- capture\_sha256 da993ddc19a857fa9b1f4ebac1a6d573848d10199c8fbc5a0ef065e6e81a837a
- attribution\_sha256 56473d2502433c6bd0dc13baf4630dd10e09c60fdd7898a78d3fd84fa974bd18
- Evidence ` native:change:3927966c7dcf638eb612fc951fc4c15ca4456dd8e780c593177be2ad197a854b ` · native · captures 0beb477c-c76a-4cf5-a92e-42c0e4c3dc8d · SHA-256 `21f92f7c756dae405f0165b21cf153f0fc0dad2e9af4e6864d843c116986fb1f`
- Evidence ` native:count:4a719b4e228fc17b2b0f9438b8433d0f3539127649b398012b65948372064818 ` · native · captures c00a7ee0-8acb-4280-a908-e6ccd73f4cd3 · SHA-256 `e1f333acf4dcd1232f07c19eb375acac9d933dd8904551042016d5562f72f583`
- Evidence ` native:count:82a83500b3b975b66aa413efe1156e7948a3f57e733196043ed10890dce5a2c8 ` · native · captures c00a7ee0-8acb-4280-a908-e6ccd73f4cd3 · SHA-256 `59bad3b93cce9b91e6be35c884837f92c44c471c3e0701911ab64ad7bf8ba3ac`
- Evidence ` native:count:d899a0efe6962bbed78a1fa7d399b7073141aae93f77e90714eb088b940ff987 ` · native · captures c00a7ee0-8acb-4280-a908-e6ccd73f4cd3 · SHA-256 `b3aaeb0304963bdd19deb0646bdf9518d539e85f357ca3a2683ad75fec7caaef`
- Evidence ` native:edge:2f296f88f5247692c27ad5cef68ebdfeb46251f28af2192cf549b7e229b35108 ` · native · captures 9233576b-97fa-401e-a445-2f4ce5da3c87 · SHA-256 `d6ce4afbfc6f923f97db55e752a18a26608de91c0c1e49b3a1737593858505af`
- Evidence ` native:edge:916ebec028f1dae16b7485f22d67560ffad7666e378adb849a3d1f333e19c19d ` · native · captures 9233576b-97fa-401e-a445-2f4ce5da3c87 · SHA-256 `1a680fc7548c2b20d7fa8b99c122b778b0bcee91f2fa6ee07f0ddf2e1d013a86`
- Evidence ` native:edge:c8cebcebcc536cfe4f0d0f56c53eb4cb7bda30dcad86502d47397d656cc8d39e ` · native · captures 9233576b-97fa-401e-a445-2f4ce5da3c87 · SHA-256 `06f8179d40aef0777ddc134c3ee1a32c2f37fed9609774f57378e978e3392024`
- Evidence ` native:metric:0dd3a770811cb7ecd17fb7788d0c3a0759d5123174d6d41c41b8bac7cb49db6d ` · native · captures a9971e92-0dc1-4750-a1de-5ecf05b68adc · SHA-256 `5a0f206321bdf25711ce4e8cc7f4c3554d9a5cbbfdf1029f2b52e43a1322761d`
- Evidence ` native:metric:12421a54b34d37aebea15fd222ee68c3617699df27b7568153cfa304cf45e67f ` · native · captures a9971e92-0dc1-4750-a1de-5ecf05b68adc · SHA-256 `951f01947fc06d90aad60efc4ae6143bffd55f772243ffd167568165fdbe667f`
- Evidence ` native:metric:1b48f14cef4861ce901c82402047038c3dca6162d44acd7b2abde2a3bc5928de ` · native · captures a9971e92-0dc1-4750-a1de-5ecf05b68adc · SHA-256 `b89566af866c7ee04221e460ec4d39416c75d3ca63472be7b274b780ee8cfe71`
- Evidence ` native:quality:06f972c51c93f23c328342a4e0f59d2cf6d50a31cb3a810e5916abb92fb3bbc4 ` · native · captures 7f6a24d5-affb-429b-99d7-df5f57a82553 · SHA-256 `f2f438defb83ee2f12efcc70fd5eda2330ab034ae895c4a505f526c97b8c0aec`
- Evidence ` native:quality:5915280898b15f7ae6efc0258d3971b05032e05e875120c91e8326ca9457b6f2 ` · native · captures 7f6a24d5-affb-429b-99d7-df5f57a82553 · SHA-256 `6f3c433eeb8c55cf33cbaecc67179bd03703c1dbd48317336207cf6ffebd3d7e`
- Evidence ` native:quality:d9deb1852072def8838aacd15b22ff3d9d4c51b441e5dc2044bb4bfd74595797 ` · native · captures 7f6a24d5-affb-429b-99d7-df5f57a82553 · SHA-256 `8a89f3ec937dce7cb166b8df4fc41c41245f28e90d9d6bd5653f6f894af67821`
- Evidence ` native:run:1b81c8e4be3cd2144e19ab3c772346c6295d6ba85bca3d858c313994d44c05a2 ` · native · captures 05bbfb2a-4476-4b88-91ea-b25bc21d44a7 · SHA-256 `51f6914c93d67620cd5d4053c26bcb6b1cd33132c658c556579fec3180b48f3a`
- Evidence ` native:run:347787ba07d72285abeae3efddb10d63408071427ac05bb93e52d052a4d14221 ` · native · captures 05bbfb2a-4476-4b88-91ea-b25bc21d44a7 · SHA-256 `e06db79f791953bd5f4e1e2a017e3fbe38c35ac11ff4efd01a517b97a334a14f`
- Evidence ` native:run:46e9ccc383b28c3711dcd05601df7efac9ce8ca94c8adcf07e0225fbc10f1f20 ` · native · captures 05bbfb2a-4476-4b88-91ea-b25bc21d44a7 · SHA-256 `6b9abc775166ab82263822f59e24b64019b4ea4d0c273a0c1f7cc49b54c77ca5`
- Evidence ` native:operational:dependencies/0 ` · native · captures 9233576b-97fa-401e-a445-2f4ce5da3c87 · SHA-256 `20a411d3c1385432d2be67084c715960fc4c7815e3e35666c46ff6653db6f4fa`
- Evidence ` native:operational:dependencies/1 ` · native · captures 9233576b-97fa-401e-a445-2f4ce5da3c87 · SHA-256 `188e6d6f63cb6764d7db6a97afd65f9f6e4504061987bae5519f93b1f8ed9439`
- Evidence ` native:operational:dependencies/2 ` · native · captures 9233576b-97fa-401e-a445-2f4ce5da3c87 · SHA-256 `acc7335be1148bc9cdb31130581aa1b256226c6faa88a87c0b7b9845954ae54d`
- Evidence ` native:operational:observed_populations/0 ` · native · captures 05bbfb2a-4476-4b88-91ea-b25bc21d44a7 · SHA-256 `efdb99ff0aca2c8ff6640272b3055eb0c9a8fdf016517e0477da969e1266761c`

## Actual provider attribution

| Stage | Provider/model | Mode | Operation | Status | Total tokens | Cost USD/source | Request |
|---|---|---|---|---|---|---|---|
| rca | gemini/gemini-helium | live | generate | ok | 3652 | 0.000000/free\_tier | f51e8145-7b04-43f1-90aa-cb81804c980a |
| recommendation | gemini/gemini-helium | live | generate | error | None | None/unknown | 594d70b3-66fc-4c89-9969-9c0041f107aa |
| recommendation | gemini/gemini-helium | live | generate | error | None | None/unknown | a7b86b23-27ae-423f-9a6c-a95e603396c0 |

## Append-only decision history


Currentness limitations
