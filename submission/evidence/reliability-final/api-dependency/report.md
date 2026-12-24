# Retained api-dependency witness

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
    "latency_ms": 179179,
    "tool_count": 3,
    "input_tokens": 10660,
    "total_tokens": 11989,
    "output_tokens": 1329,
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
      "call_id": "ref-0002",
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
            "original_sha256": "1eada33425481c48d0c32cf4f718d13156b3e088123903ba671add31337e0154",
            "sanitized_sha256": "3296d1bca28c83b43496cd1ffc0c07343edd23a19d0bef11fa26bd9b75b98acf"
          },
          {
            "kind": "configuration",
            "path": "settings.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "security_flags": [],
            "original_sha256": "f036681db4df9e2e9d5805f5a7d6b28eaf9154387869b78d330d2629057813a5",
            "sanitized_sha256": "24c9ac539367c923348600650adc0fb81ef53210a41c8afd52a71c94b53efb19"
          },
          {
            "kind": "logs",
            "path": "logs.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "security_flags": [
              "possible_prompt_injection"
            ],
            "original_sha256": "9a6987db3680158fcc619fc5c23680f248d034f3838497a671341289ba3b621e",
            "sanitized_sha256": "fc5bbd3d4a8f8d88b7d36a3252af23a5852df98983ebb3fad84eee8ed1bfa783"
          },
          {
            "kind": "repository",
            "path": "repository.txt",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "security_flags": [],
            "original_sha256": "4cbc68858c4dd34561a1d4f3c32539494b7a765147b02b5f3fdbe38d225de5af",
            "sanitized_sha256": "4cbc68858c4dd34561a1d4f3c32539494b7a765147b02b5f3fdbe38d225de5af"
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
            "original_sha256": "8115d5fc3450d93cb0190eabd94a4d7062b0fa9f87f436d81218dbaa49c1a59f",
            "sanitized_sha256": "8453ad8af467baa9a6266f4e6bce699fdd3d4e6452240bfaf5d708efe2f63e06"
          },
          {
            "kind": "telemetry",
            "path": "observations.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "security_flags": [],
            "original_sha256": "a1ed7c45dc4ed93c90f3b16bb9541069975571a0668eac0af212ff28552a2dd2",
            "sanitized_sha256": "5abe8ca8f3161041379e6d25b5d28014aa45c5319d585a232d3d6992d10b9e69"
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
      "retrieved_at": "2026-12-24 08:53:40.222803+00:00",
      "response_sha256": "3f42b32e799085aecb1ad79f1e9b89eb17abfb7f7376df940aa58c4471df2792",
      "investigation_id": "ref-0001"
    },
    {
      "seq": 2,
      "call_id": "ref-0003",
      "response": {
        "origin": "imported_snapshot",
        "status": "partial",
        "matched": 16,
        "records": [
          {
            "ref": "records.json#/checks/0",
            "data": {
              "id": "c1",
              "kind": "rate_limit",
              "failed": 0,
              "expected": 200,
              "observed": 200,
              "observer": "validator",
              "component": "process/n5a",
              "inspected": 43,
              "effective_at": "2026-12-22T07:30:00Z",
              "execution_id": "r1"
            },
            "kind": "check",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "1eada33425481c48d0c32cf4f718d13156b3e088123903ba671add31337e0154",
            "sanitized_sha256": "3296d1bca28c83b43496cd1ffc0c07343edd23a19d0bef11fa26bd9b75b98acf"
          },
          {
            "ref": "records.json#/checks/1",
            "data": {
              "id": "c2",
              "kind": "rate_limit",
              "failed": 43,
              "expected": 200,
              "observed": 429,
              "observer": "validator",
              "component": "process/n5a",
              "inspected": 43,
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "check",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "1eada33425481c48d0c32cf4f718d13156b3e088123903ba671add31337e0154",
            "sanitized_sha256": "3296d1bca28c83b43496cd1ffc0c07343edd23a19d0bef11fa26bd9b75b98acf"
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
              "component": "process/n5a",
              "inspected": 43,
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "check",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "1eada33425481c48d0c32cf4f718d13156b3e088123903ba671add31337e0154",
            "sanitized_sha256": "3296d1bca28c83b43496cd1ffc0c07343edd23a19d0bef11fa26bd9b75b98acf"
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
              "component": "process/n5a",
              "blocked_by": null
            },
            "kind": "execution",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "1eada33425481c48d0c32cf4f718d13156b3e088123903ba671add31337e0154",
            "sanitized_sha256": "3296d1bca28c83b43496cd1ffc0c07343edd23a19d0bef11fa26bd9b75b98acf"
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
              "component": "process/n5a",
              "blocked_by": null
            },
            "kind": "execution",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "1eada33425481c48d0c32cf4f718d13156b3e088123903ba671add31337e0154",
            "sanitized_sha256": "3296d1bca28c83b43496cd1ffc0c07343edd23a19d0bef11fa26bd9b75b98acf"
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
              "component": "view/n5b",
              "blocked_by": "r2"
            },
            "kind": "execution",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "1eada33425481c48d0c32cf4f718d13156b3e088123903ba671add31337e0154",
            "sanitized_sha256": "3296d1bca28c83b43496cd1ffc0c07343edd23a19d0bef11fa26bd9b75b98acf"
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
              "component": "control/n5c",
              "blocked_by": null
            },
            "kind": "execution",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "1eada33425481c48d0c32cf4f718d13156b3e088123903ba671add31337e0154",
            "sanitized_sha256": "3296d1bca28c83b43496cd1ffc0c07343edd23a19d0bef11fa26bd9b75b98acf"
          },
          {
            "ref": "records.json#/dependencies/0",
            "data": {
              "upstream": "service/n5d",
              "valid_to": null,
              "downstream": "process/n5a",
              "valid_from": "2026-12-22T00:00:00Z"
            },
            "kind": "dependency",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "1eada33425481c48d0c32cf4f718d13156b3e088123903ba671add31337e0154",
            "sanitized_sha256": "3296d1bca28c83b43496cd1ffc0c07343edd23a19d0bef11fa26bd9b75b98acf"
          },
          {
            "ref": "records.json#/dependencies/1",
            "data": {
              "upstream": "process/n5a",
              "valid_to": null,
              "downstream": "view/n5b",
              "valid_from": "2026-12-22T00:00:00Z"
            },
            "kind": "dependency",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "1eada33425481c48d0c32cf4f718d13156b3e088123903ba671add31337e0154",
            "sanitized_sha256": "3296d1bca28c83b43496cd1ffc0c07343edd23a19d0bef11fa26bd9b75b98acf"
          },
          {
            "ref": "records.json#/policies/0",
            "data": {
              "owner": "data-operations",
              "valid_to": null,
              "component": "process/n5a",
              "valid_from": "2026-12-22T00:00:00Z",
              "business_service": "Order analytics",
              "minimum_window_output": 43
            },
            "kind": "policy",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "1eada33425481c48d0c32cf4f718d13156b3e088123903ba671add31337e0154",
            "sanitized_sha256": "3296d1bca28c83b43496cd1ffc0c07343edd23a19d0bef11fa26bd9b75b98acf"
          },
          {
            "ref": "requirements.json#/facts/0",
            "data": {
              "id": "f1",
              "role": "required",
              "value": 200,
              "check_id": "c1",
              "attribute": "response_status",
              "component": "process/n5a",
              "effective_at": "2026-12-22T07:30:00Z",
              "execution_id": "r1"
            },
            "kind": "fact",
            "path": "requirements.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "configuration",
            "original_sha256": "8115d5fc3450d93cb0190eabd94a4d7062b0fa9f87f436d81218dbaa49c1a59f",
            "sanitized_sha256": "8453ad8af467baa9a6266f4e6bce699fdd3d4e6452240bfaf5d708efe2f63e06"
          },
          {
            "ref": "requirements.json#/facts/1",
            "data": {
              "id": "f2",
              "role": "required",
              "value": 200,
              "check_id": "c2",
              "attribute": "response_status",
              "component": "process/n5a",
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "fact",
            "path": "requirements.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "configuration",
            "original_sha256": "8115d5fc3450d93cb0190eabd94a4d7062b0fa9f87f436d81218dbaa49c1a59f",
            "sanitized_sha256": "8453ad8af467baa9a6266f4e6bce699fdd3d4e6452240bfaf5d708efe2f63e06"
          },
          {
            "ref": "requirements.json#/facts/2",
            "data": {
              "id": "f3",
              "role": "required",
              "value": true,
              "check_id": "c3",
              "attribute": "service_reachable",
              "component": "process/n5a",
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "fact",
            "path": "requirements.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "configuration",
            "original_sha256": "8115d5fc3450d93cb0190eabd94a4d7062b0fa9f87f436d81218dbaa49c1a59f",
            "sanitized_sha256": "8453ad8af467baa9a6266f4e6bce699fdd3d4e6452240bfaf5d708efe2f63e06"
          },
          {
            "ref": "observations.json#/facts/0",
            "data": {
              "id": "f1",
              "role": "actual",
              "value": 200,
              "check_id": "c1",
              "attribute": "response_status",
              "component": "service/n5d",
              "applies_to": "process/n5a",
              "effective_at": "2026-12-22T07:30:00Z",
              "execution_id": "r1"
            },
            "kind": "fact",
            "path": "observations.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "a1ed7c45dc4ed93c90f3b16bb9541069975571a0668eac0af212ff28552a2dd2",
            "sanitized_sha256": "5abe8ca8f3161041379e6d25b5d28014aa45c5319d585a232d3d6992d10b9e69"
          },
          {
            "ref": "observations.json#/facts/1",
            "data": {
              "id": "f2",
              "role": "actual",
              "value": 429,
              "check_id": "c2",
              "attribute": "response_status",
              "component": "service/n5d",
              "applies_to": "process/n5a",
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "fact",
            "path": "observations.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "a1ed7c45dc4ed93c90f3b16bb9541069975571a0668eac0af212ff28552a2dd2",
            "sanitized_sha256": "5abe8ca8f3161041379e6d25b5d28014aa45c5319d585a232d3d6992d10b9e69"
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
      "retrieved_at": "2026-12-24 08:53:40.259204+00:00",
      "response_sha256": "e7f2d32d80a071a38e1cd988a37ae6603e25f723e88eff6a9b5ef94c9bf34564",
      "investigation_id": "ref-0001"
    },
    {
      "seq": 3,
      "call_id": "ref-0005",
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
              "component": "process/n5a",
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "fact",
            "path": "observations.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "a1ed7c45dc4ed93c90f3b16bb9541069975571a0668eac0af212ff28552a2dd2",
            "sanitized_sha256": "5abe8ca8f3161041379e6d25b5d28014aa45c5319d585a232d3d6992d10b9e69"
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
      "retrieved_at": "2026-12-24 08:53:40.268076+00:00",
      "response_sha256": "f470e23c7047ca7d9c3941dee71cf0d3dfa06507bd4c8d396e3a28fa3be0979c",
      "investigation_id": "ref-0001"
    }
  ],
  "input_sha256": "33e7b1b075589037d6110c8a496996efc8f05564b30915adfa23da80da71d5c2",
  "execution_mode": "live",
  "schema_version": "imported-report-1",
  "investigation_id": "ref-0001",
  "missing_evidence": [
    "invalid_draft"
  ],
  "termination_code": "invalid_draft"
}
```
