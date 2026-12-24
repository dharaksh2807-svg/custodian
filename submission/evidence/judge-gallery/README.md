# Judge reading room — retained genuine investigations

**Credential-free, read-only, zero provider requests to inspect.** These static reports remain accessible when the live application's import quota is full, a session expires or an AI provider is unavailable. Open any case below, then follow its report JSON and full recorded trace links. No upload, access token or provider key is needed.

| Retained genuine result | Execution environment | Host outcome | Actual historical usage |
| --- | --- | --- | --- |
| [Native filtering](native/README.md) | Local synthetic LogiFlow | Diagnosed `normalize_transform` / filtering, 100/100 evidence strength | 1 Groq generation, 6 tools, 4,853 tokens, 4.491 seconds |
| [Hosted sample quorum](hosted-sample/README.md) | Railway, supplied synthetic snapshot | Diagnosed `warehouse/loader` / replica-quorum precondition, 100/100 evidence strength | 2 Gemini generations, 4 tools, 6,348 tokens, 30.924 seconds |
| [Hosted custom access denial](hosted-custom/README.md) | Railway, supplied synthetic snapshot | Diagnosed `collector/node-b` / permission precondition, 100/100 evidence strength | 2 Groq generations, 3 tools, 5,517 tokens, 61.814 seconds |

Times above are job wall times. Original reports also retain their separately recorded verification/report latency. Token totals are provider-reported and can include reasoning tokens. The three historical records used five operations and 16,718 measured tokens in total. Publishing and viewing these copies uses zero new provider operations.

## What to inspect

1. Read the result, environment and original execution time at the top of the case page.
2. Follow the causal chain and evidence table, then compare the baseline, affected output, rival and unaffected control.
3. Open the complete sanitized trace for captured observations, public model hypotheses, translations, verification and provider accounting.
4. Read the case limitations and provenance before interpreting the result.

## Result categories

| Category | Meaning |
| --- | --- |
| Retained genuine result | An actual completed provider execution, preserved for inspection here. Viewing it creates no new investigation. |
| Fresh execution | A new provider-backed job from the live dashboard, subject to authorization, quotas, availability and evidence verification. |
| Mock investigation | An explicitly labeled local transport/model fixture that uses no live provider. |
| Deterministic demonstration | A labeled zero-provider verification workflow over public synthetic snapshots. |

A 100/100 score is the unchanged host evidence-strength heuristic. It is not a measured diagnostic-accuracy percentage. These three selected successes establish their recorded scope. All [historical packages and unsuccessful cases](../README.md), [current limitations](../../../docs/PHASE_09D_ACCEPTANCE_REPORT.md) and [latest provider-failure records](../deadline-final/README.md) remain available. External independent evaluation and broader genuine class qualification remain outstanding.

## Privacy and access boundary

These are sanitized public copies. The original imported investigations remain private to their live browser sessions. Publishing a copy grants no session, upload, provider-profile or owner authority. No live authorization rule is changed. Per-case wrappers describe consistent UUID pseudonymization, omitted private fields and private-original digests. [SHA-256 manifest](../SHA256SUMS) checks public bytes. Public projections cannot authenticate private original bytes without access to those originals.

## Reproduce public-copy integrity checks

From a local clone, verify the shared public files with the repository checksum manifest.

```sh
cd submission/evidence
shasum -a 256 -c SHA256SUMS
```

Each case also provides `checksums.json` for its parsed report, recorded execution and captured-response payloads. Its public digest uses SHA-256 over UTF-8 `json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)`. Original-response hashes refer to private originals. Public-response hashes refer to the sanitized payload at the declared JSON pointer.

[Machine-readable case index](cases.json) · [Live dashboard](https://custodian-production-aa92298d.up.railway.app) · [Provider readiness](../../../docs/JUDGE_PROVIDER_READINESS.md) · [Setup and all six submission deliverables](../../../README.md)
