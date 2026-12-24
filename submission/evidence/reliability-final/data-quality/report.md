# Retained data-quality witness

Retained genuine provider-backed development witness. This export preserves the original failed or inconclusive result. No new provider operation was executed for this projection.

UUIDs consistently pseudonymized per case. Credentials, account/scope/session identifiers and network/local-user paths removed. Original digests identify private source bytes. Public bytes have separate SHA256SUMS.

The original result is separate from the corrected offline replay in the parent index. Confidence is an uncalibrated evidence-strength heuristic.

[Machine-readable report](report.json) · [Actual tool and public diagnostic trace](trace.json)

## Recorded result

- Outcome **inconclusive**
- Host evidence-strength score **0/100**
- Termination `invalid_draft`
- Root cause unselected

### Recorded evidence gaps

- invalid_draft

### Complete projected report

```json
{
  "usage": {
    "model_id": "openai/gpt-oss-120b",
    "latency_ms": 178979,
    "tool_count": 3,
    "input_tokens": 10639,
    "total_tokens": 11850,
    "output_tokens": 1211,
    "request_count": 3
  },
  "claims": [],
  "origin": "imported_snapshot",
  "policy": {
    "version": "imported-investigation-v2",
    "causal_sha256": "e539d5b8784ea2297320584405a878528c8aa7756f69931461463be710fcccde",
    "source_sha256": "05c848d9fe1169a02c99d8f5628d49ec831ee9a61da74135468d87cff4237c46",
    "masking_sha256": "c14523dead5646b8012256c871d92354aed9e7039db5da53dde982dbbddd42c1",
    "runtime_sha256": "d21a50c9dde500930e24d6d3a455f603b2cd106c95001943f03e356c6688b784",
    "scoring_sha256": "4cb3bcc7cb7ff11dac0d74c932d5e2d5f66976af09e3baeebfe087e1f3fc70b7",
    "verifier_sha256": "c05464d295ca2c5202a50817b55619aff91f3007732912b2050c3f396edb5895",
    "admission_sha256": "cf680c265963a85dbdd151f8e3c831eeb0484876b05b1f130f0a5a049b57bec0",
    "mechanism_sha256": "6eb2b68fea44a0820732972c2e2dfdf51659b12e81ea45acec508e45b268d0f9",
    "redaction_sha256": "5526e3244474c9bd9cb61fc3319ee0646440483fa4865e5066ecd2f6fd93bf20",
    "diagnostic_sha256": "a0c901734fd9a2536a291b1011f30d5958fe1c4f9e2c0d153911ad0aebff7c49",
    "inspection_sha256": "467d4bbe436edd866ad804b3ad11c521f2204ea0c8d144180d0ada4646164bba",
    "api_admission_sha256": "71186efc0a2ed1171dbe6ea1d45c7bff8fe5807c2fe4b5007d22ee68a9647c19"
  },
  "outcome": "inconclusive",
  "confidence": {
    "kind": "uncalibrated_heuristic",
    "score": 0
  },
  "root_cause": null,
  "tool_calls": [
    {
      "seq": 1,
      "call_id": "ref-0009",
      "response": {
        "origin": "imported_snapshot",
        "status": "complete",
        "matched": 7,
        "records": [
          {
            "kind": "telemetry",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "security_flags": [],
            "original_sha256": "a9be93043a803a89edaf36a2672c6df0b46de6186cca1293b669801699660f10",
            "sanitized_sha256": "4cc32243ffff9e6258b6a63b5fdfb30796cbb28ba3953fa22fbea4220c227b02"
          },
          {
            "kind": "configuration",
            "path": "settings.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "security_flags": [],
            "original_sha256": "451077a6cb94d9fa5ddbc3baa7e311b96078c73fdbf64d68e8ce1cf9eccf3c34",
            "sanitized_sha256": "6e66b68692f3fa1f2e1bfb16d0eb0ff72e61b690ac3fab454b3dd3b6f9529214"
          },
          {
            "kind": "logs",
            "path": "logs.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "security_flags": [
              "possible_prompt_injection"
            ],
            "original_sha256": "f7f5187b70954ec21c6151404961b13524ca6bd0d2b41c2af2e140adc4d59e5b",
            "sanitized_sha256": "aca24987a22caae4f05bbafa8fdfd00fe206cd12b1a8156d61578f044f5c637e"
          },
          {
            "kind": "repository",
            "path": "repository.txt",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "security_flags": [],
            "original_sha256": "dea4fd8c42a33537e7b6a050f36885c8f09c4e24a2c88955a4bf748b0eab1320",
            "sanitized_sha256": "dea4fd8c42a33537e7b6a050f36885c8f09c4e24a2c88955a4bf748b0eab1320"
          },
          {
            "kind": "history",
            "path": "history.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "security_flags": [],
            "original_sha256": "25bf86ae302ed6349b575e2ea4fa86a9f12685f175b74affb1428e09fc3983ee",
            "sanitized_sha256": "1cac2232a4d434521c7671dfd41a650424036d036f221efe663853a046179914"
          },
          {
            "kind": "configuration",
            "path": "requirements.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "security_flags": [],
            "original_sha256": "6f251c72b9b5ccc1352ee23c4f818e34a2be99555aa5aa5dfb912cdeea714b7d",
            "sanitized_sha256": "ce6023608ca090ada4ed082d2f4baf1e6ca8fa9170e1860062f776610aaa76bc"
          },
          {
            "kind": "telemetry",
            "path": "observations.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "security_flags": [],
            "original_sha256": "9df7d4e37caf6450f31ef0fa8bba6085a15bee3c02db51213b709834a5daa933",
            "sanitized_sha256": "4bcd2dbbc8536277869ba834fa058db3b0f51fba89de49d30ab1683eaa4e44ca"
          }
        ],
        "returned": 7,
        "authority": "read_only_snapshot",
        "next_offset": null
      },
      "arguments": {
        "kind": null,
        "path": null,
        "offset": 0,
        "component": null,
        "operation": "list_snapshots"
      },
      "retrieved_at": "2026-12-24 08:56:40.465775+00:00",
      "response_sha256": "af6f1035d54c4ed8d8b7ec64551ca8e3555c059782d0e727f89a545b1d399e93",
      "investigation_id": "ref-0008"
    },
    {
      "seq": 2,
      "call_id": "ref-0004",
      "response": {
        "origin": "imported_snapshot",
        "status": "partial",
        "matched": 16,
        "records": [
          {
            "ref": "records.json#/checks/0",
            "data": {
              "id": "c1",
              "kind": "quality",
              "failed": 0,
              "expected": 0,
              "observed": 0,
              "observer": "validator",
              "component": "process/n6a",
              "inspected": 43,
              "effective_at": "2026-12-22T07:30:00Z",
              "execution_id": "r1"
            },
            "kind": "check",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "a9be93043a803a89edaf36a2672c6df0b46de6186cca1293b669801699660f10",
            "sanitized_sha256": "4cc32243ffff9e6258b6a63b5fdfb30796cbb28ba3953fa22fbea4220c227b02"
          },
          {
            "ref": "records.json#/checks/1",
            "data": {
              "id": "c2",
              "kind": "quality",
              "failed": 43,
              "expected": 0,
              "observed": 9,
              "observer": "validator",
              "component": "process/n6a",
              "inspected": 43,
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "check",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "a9be93043a803a89edaf36a2672c6df0b46de6186cca1293b669801699660f10",
            "sanitized_sha256": "4cc32243ffff9e6258b6a63b5fdfb30796cbb28ba3953fa22fbea4220c227b02"
          },
          {
            "ref": "records.json#/checks/2",
            "data": {
              "id": "c3",
              "kind": "availability",
              "failed": 0,
              "expected": true,
              "observed": true,
              "observer": "validator",
              "component": "process/n6a",
              "inspected": 43,
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "check",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "a9be93043a803a89edaf36a2672c6df0b46de6186cca1293b669801699660f10",
            "sanitized_sha256": "4cc32243ffff9e6258b6a63b5fdfb30796cbb28ba3953fa22fbea4220c227b02"
          },
          {
            "ref": "records.json#/executions/0",
            "data": {
              "id": "r1",
              "end": "2026-12-22T07:50:00Z",
              "input": 43,
              "start": "2026-12-22T07:40:00Z",
              "state": "succeeded",
              "output": 43,
              "observer": "executor",
              "rejected": 0,
              "check_ids": [
                "c1"
              ],
              "component": "process/n6a",
              "blocked_by": null
            },
            "kind": "execution",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "a9be93043a803a89edaf36a2672c6df0b46de6186cca1293b669801699660f10",
            "sanitized_sha256": "4cc32243ffff9e6258b6a63b5fdfb30796cbb28ba3953fa22fbea4220c227b02"
          },
          {
            "ref": "records.json#/executions/1",
            "data": {
              "id": "r2",
              "end": "2026-12-22T08:01:00Z",
              "input": 43,
              "start": "2026-12-22T08:00:00Z",
              "state": "failed",
              "output": 0,
              "observer": "executor",
              "rejected": 43,
              "check_ids": [
                "c2",
                "c3"
              ],
              "component": "process/n6a",
              "blocked_by": null
            },
            "kind": "execution",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "a9be93043a803a89edaf36a2672c6df0b46de6186cca1293b669801699660f10",
            "sanitized_sha256": "4cc32243ffff9e6258b6a63b5fdfb30796cbb28ba3953fa22fbea4220c227b02"
          },
          {
            "ref": "records.json#/executions/2",
            "data": {
              "id": "r3",
              "end": "2026-12-22T08:02:00Z",
              "input": 43,
              "start": "2026-12-22T08:01:00Z",
              "state": "failed",
              "output": 0,
              "observer": "executor",
              "rejected": 43,
              "check_ids": [],
              "component": "view/n6b",
              "blocked_by": "r2"
            },
            "kind": "execution",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "a9be93043a803a89edaf36a2672c6df0b46de6186cca1293b669801699660f10",
            "sanitized_sha256": "4cc32243ffff9e6258b6a63b5fdfb30796cbb28ba3953fa22fbea4220c227b02"
          },
          {
            "ref": "records.json#/executions/3",
            "data": {
              "id": "r4",
              "end": "2026-12-22T08:01:00Z",
              "input": 43,
              "start": "2026-12-22T08:00:00Z",
              "state": "succeeded",
              "output": 43,
              "observer": "executor",
              "rejected": 0,
              "check_ids": [],
              "component": "control/n6c",
              "blocked_by": null
            },
            "kind": "execution",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "a9be93043a803a89edaf36a2672c6df0b46de6186cca1293b669801699660f10",
            "sanitized_sha256": "4cc32243ffff9e6258b6a63b5fdfb30796cbb28ba3953fa22fbea4220c227b02"
          },
          {
            "ref": "records.json#/dependencies/0",
            "data": {
              "upstream": "service/n6d",
              "valid_to": null,
              "downstream": "process/n6a",
              "valid_from": "2026-12-22T00:00:00Z"
            },
            "kind": "dependency",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "a9be93043a803a89edaf36a2672c6df0b46de6186cca1293b669801699660f10",
            "sanitized_sha256": "4cc32243ffff9e6258b6a63b5fdfb30796cbb28ba3953fa22fbea4220c227b02"
          },
          {
            "ref": "records.json#/dependencies/1",
            "data": {
              "upstream": "process/n6a",
              "valid_to": null,
              "downstream": "view/n6b",
              "valid_from": "2026-12-22T00:00:00Z"
            },
            "kind": "dependency",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "a9be93043a803a89edaf36a2672c6df0b46de6186cca1293b669801699660f10",
            "sanitized_sha256": "4cc32243ffff9e6258b6a63b5fdfb30796cbb28ba3953fa22fbea4220c227b02"
          },
          {
            "ref": "records.json#/policies/0",
            "data": {
              "owner": "data-operations",
              "valid_to": null,
              "component": "process/n6a",
              "valid_from": "2026-12-22T00:00:00Z",
              "business_service": "Order analytics",
              "minimum_window_output": 43
            },
            "kind": "policy",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "a9be93043a803a89edaf36a2672c6df0b46de6186cca1293b669801699660f10",
            "sanitized_sha256": "4cc32243ffff9e6258b6a63b5fdfb30796cbb28ba3953fa22fbea4220c227b02"
          },
          {
            "ref": "requirements.json#/facts/0",
            "data": {
              "id": "f1",
              "role": "required",
              "value": 0,
              "check_id": "c1",
              "attribute": "invalid_quantity_rows",
              "component": "process/n6a",
              "effective_at": "2026-12-22T07:30:00Z",
              "execution_id": "r1"
            },
            "kind": "fact",
            "path": "requirements.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "configuration",
            "original_sha256": "6f251c72b9b5ccc1352ee23c4f818e34a2be99555aa5aa5dfb912cdeea714b7d",
            "sanitized_sha256": "ce6023608ca090ada4ed082d2f4baf1e6ca8fa9170e1860062f776610aaa76bc"
          },
          {
            "ref": "requirements.json#/facts/1",
            "data": {
              "id": "f2",
              "role": "required",
              "value": 0,
              "check_id": "c2",
              "attribute": "invalid_quantity_rows",
              "component": "process/n6a",
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "fact",
            "path": "requirements.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "configuration",
            "original_sha256": "6f251c72b9b5ccc1352ee23c4f818e34a2be99555aa5aa5dfb912cdeea714b7d",
            "sanitized_sha256": "ce6023608ca090ada4ed082d2f4baf1e6ca8fa9170e1860062f776610aaa76bc"
          },
          {
            "ref": "requirements.json#/facts/2",
            "data": {
              "id": "f3",
              "role": "required",
              "value": true,
              "check_id": "c3",
              "attribute": "service_reachable",
              "component": "process/n6a",
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "fact",
            "path": "requirements.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "configuration",
            "original_sha256": "6f251c72b9b5ccc1352ee23c4f818e34a2be99555aa5aa5dfb912cdeea714b7d",
            "sanitized_sha256": "ce6023608ca090ada4ed082d2f4baf1e6ca8fa9170e1860062f776610aaa76bc"
          },
          {
            "ref": "observations.json#/facts/0",
            "data": {
              "id": "f1",
              "role": "actual",
              "value": 0,
              "check_id": "c1",
              "attribute": "invalid_quantity_rows",
              "component": "service/n6d",
              "applies_to": "process/n6a",
              "effective_at": "2026-12-22T07:30:00Z",
              "execution_id": "r1"
            },
            "kind": "fact",
            "path": "observations.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "9df7d4e37caf6450f31ef0fa8bba6085a15bee3c02db51213b709834a5daa933",
            "sanitized_sha256": "4bcd2dbbc8536277869ba834fa058db3b0f51fba89de49d30ab1683eaa4e44ca"
          },
          {
            "ref": "observations.json#/facts/1",
            "data": {
              "id": "f2",
              "role": "actual",
              "value": 9,
              "check_id": "c2",
              "attribute": "invalid_quantity_rows",
              "component": "service/n6d",
              "applies_to": "process/n6a",
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "fact",
            "path": "observations.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "9df7d4e37caf6450f31ef0fa8bba6085a15bee3c02db51213b709834a5daa933",
            "sanitized_sha256": "4bcd2dbbc8536277869ba834fa058db3b0f51fba89de49d30ab1683eaa4e44ca"
          }
        ],
        "returned": 15,
        "authority": "read_only_snapshot",
        "next_offset": 15
      },
      "arguments": {
        "kind": null,
        "path": null,
        "offset": 0,
        "component": null,
        "operation": "get_records"
      },
      "retrieved_at": "2026-12-24 08:56:40.501511+00:00",
      "response_sha256": "e40ce89379f4ee2695123a143b33d32c1004b5c360e26fc3125e6eeb1c18e9ee",
      "investigation_id": "ref-0008"
    },
    {
      "seq": 3,
      "call_id": "ref-0003",
      "response": {
        "origin": "imported_snapshot",
        "status": "partial",
        "matched": 16,
        "records": [
          {
            "ref": "observations.json#/facts/2",
            "data": {
              "id": "f3",
              "role": "actual",
              "value": true,
              "check_id": "c3",
              "attribute": "service_reachable",
              "component": "process/n6a",
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "fact",
            "path": "observations.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "9df7d4e37caf6450f31ef0fa8bba6085a15bee3c02db51213b709834a5daa933",
            "sanitized_sha256": "4bcd2dbbc8536277869ba834fa058db3b0f51fba89de49d30ab1683eaa4e44ca"
          }
        ],
        "returned": 1,
        "authority": "read_only_snapshot",
        "next_offset": null
      },
      "arguments": {
        "kind": null,
        "path": null,
        "offset": 15,
        "component": null,
        "operation": "get_records"
      },
      "retrieved_at": "2026-12-24 08:56:40.509951+00:00",
      "response_sha256": "2e5c654db87efdaa7dc6440e9349c3bcfd16e1808a6ea3eef6ef137ea3d07fd1",
      "investigation_id": "ref-0008"
    }
  ],
  "input_sha256": "59d81bee7701b398bb7a402c26f692971a853073b8f23beedbeca2f5932ba127",
  "execution_mode": "live",
  "schema_version": "imported-report-1",
  "investigation_id": "ref-0008",
  "missing_evidence": [
    "invalid_draft"
  ],
  "termination_code": "invalid_draft"
}
```
