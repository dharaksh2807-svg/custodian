# Retained healthy witness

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
    "latency_ms": 178860,
    "tool_count": 3,
    "input_tokens": 11255,
    "total_tokens": 12232,
    "output_tokens": 977,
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
      "call_id": "ref-0003",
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
            "original_sha256": "86cbd3c40b4b7bbec939b46d2810d0ddda39db9ff5f4af6c415b52985e21d367",
            "sanitized_sha256": "362ea36b51e1ce6cd3350e98cc96d722317b7fd50d999a42891f091c71776bf4"
          },
          {
            "kind": "configuration",
            "path": "settings.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "security_flags": [],
            "original_sha256": "71298206e5f702058fa15ddb70c7106ba50d2976c357deac430f4397aebb92ef",
            "sanitized_sha256": "8596c8a7bd6206504042f5e4a14d07c823a6fe665d577fd643616b1d88fe24fe"
          },
          {
            "kind": "logs",
            "path": "logs.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "security_flags": [],
            "original_sha256": "99722d34bd4e4d3a013dd4978e5c22baf0e2bc6d3773f0470fd61a1ac4af2277",
            "sanitized_sha256": "7980bdf54e8127bee4eb205aba0491179ede84d9735e9a59180b7d2c493db4b5"
          },
          {
            "kind": "repository",
            "path": "repository.txt",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "security_flags": [],
            "original_sha256": "c36d7a7fb5f79978961d75cebceef65ac56ed32cdbb061ae8e461f12f39cc124",
            "sanitized_sha256": "c36d7a7fb5f79978961d75cebceef65ac56ed32cdbb061ae8e461f12f39cc124"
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
            "original_sha256": "b941674ee2a1a8a597bf714ade26410679d4b01053d52c562c967425a757474e",
            "sanitized_sha256": "3efd7438406ce20354d683f198d65ccdc818b2dd9b7707897126947f7db92201"
          },
          {
            "kind": "telemetry",
            "path": "observations.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "security_flags": [],
            "original_sha256": "a8bd8b1dd357f57668e196a4264593b6249a34c9efc63f8ec5cdeda3222e48e6",
            "sanitized_sha256": "769c15efc56db63246b8bd68df2ef16094fc4f514d9225eb7dc862a7cda326bd"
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
      "retrieved_at": "2026-12-24 09:07:41.079725+00:00",
      "response_sha256": "4974e28069928b4a76355ea5039a84f406b0f9ceb17b4682a8c962aab0a60e09",
      "investigation_id": "ref-0007"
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
              "kind": "configuration",
              "failed": 0,
              "expected": "epoch-7",
              "observed": "epoch-7",
              "observer": "validator",
              "component": "process/n8a",
              "inspected": 43,
              "effective_at": "2026-12-22T07:30:00Z",
              "execution_id": "r1"
            },
            "kind": "check",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "86cbd3c40b4b7bbec939b46d2810d0ddda39db9ff5f4af6c415b52985e21d367",
            "sanitized_sha256": "362ea36b51e1ce6cd3350e98cc96d722317b7fd50d999a42891f091c71776bf4"
          },
          {
            "ref": "records.json#/checks/1",
            "data": {
              "id": "c2",
              "kind": "configuration",
              "failed": 0,
              "expected": "epoch-7",
              "observed": "epoch-7",
              "observer": "validator",
              "component": "process/n8a",
              "inspected": 43,
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "check",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "86cbd3c40b4b7bbec939b46d2810d0ddda39db9ff5f4af6c415b52985e21d367",
            "sanitized_sha256": "362ea36b51e1ce6cd3350e98cc96d722317b7fd50d999a42891f091c71776bf4"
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
              "component": "process/n8a",
              "inspected": 43,
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "check",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "86cbd3c40b4b7bbec939b46d2810d0ddda39db9ff5f4af6c415b52985e21d367",
            "sanitized_sha256": "362ea36b51e1ce6cd3350e98cc96d722317b7fd50d999a42891f091c71776bf4"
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
              "component": "process/n8a",
              "blocked_by": null
            },
            "kind": "execution",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "86cbd3c40b4b7bbec939b46d2810d0ddda39db9ff5f4af6c415b52985e21d367",
            "sanitized_sha256": "362ea36b51e1ce6cd3350e98cc96d722317b7fd50d999a42891f091c71776bf4"
          },
          {
            "ref": "records.json#/executions/1",
            "data": {
              "id": "r2",
              "end": "2026-12-22T08:01:00Z",
              "input": 43,
              "start": "2026-12-22T08:00:00Z",
              "state": "succeeded",
              "output": 43,
              "observer": "executor",
              "rejected": 0,
              "check_ids": [
                "c2",
                "c3"
              ],
              "component": "process/n8a",
              "blocked_by": null
            },
            "kind": "execution",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "86cbd3c40b4b7bbec939b46d2810d0ddda39db9ff5f4af6c415b52985e21d367",
            "sanitized_sha256": "362ea36b51e1ce6cd3350e98cc96d722317b7fd50d999a42891f091c71776bf4"
          },
          {
            "ref": "records.json#/executions/2",
            "data": {
              "id": "r3",
              "end": "2026-12-22T08:02:00Z",
              "input": 43,
              "start": "2026-12-22T08:01:00Z",
              "state": "succeeded",
              "output": 43,
              "observer": "executor",
              "rejected": 0,
              "check_ids": [],
              "component": "view/n8b",
              "blocked_by": null
            },
            "kind": "execution",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "86cbd3c40b4b7bbec939b46d2810d0ddda39db9ff5f4af6c415b52985e21d367",
            "sanitized_sha256": "362ea36b51e1ce6cd3350e98cc96d722317b7fd50d999a42891f091c71776bf4"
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
              "component": "control/n8c",
              "blocked_by": null
            },
            "kind": "execution",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "86cbd3c40b4b7bbec939b46d2810d0ddda39db9ff5f4af6c415b52985e21d367",
            "sanitized_sha256": "362ea36b51e1ce6cd3350e98cc96d722317b7fd50d999a42891f091c71776bf4"
          },
          {
            "ref": "records.json#/dependencies/0",
            "data": {
              "upstream": "service/n8d",
              "valid_to": null,
              "downstream": "process/n8a",
              "valid_from": "2026-12-22T00:00:00Z"
            },
            "kind": "dependency",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "86cbd3c40b4b7bbec939b46d2810d0ddda39db9ff5f4af6c415b52985e21d367",
            "sanitized_sha256": "362ea36b51e1ce6cd3350e98cc96d722317b7fd50d999a42891f091c71776bf4"
          },
          {
            "ref": "records.json#/dependencies/1",
            "data": {
              "upstream": "process/n8a",
              "valid_to": null,
              "downstream": "view/n8b",
              "valid_from": "2026-12-22T00:00:00Z"
            },
            "kind": "dependency",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "86cbd3c40b4b7bbec939b46d2810d0ddda39db9ff5f4af6c415b52985e21d367",
            "sanitized_sha256": "362ea36b51e1ce6cd3350e98cc96d722317b7fd50d999a42891f091c71776bf4"
          },
          {
            "ref": "records.json#/policies/0",
            "data": {
              "owner": "data-operations",
              "valid_to": null,
              "component": "process/n8a",
              "valid_from": "2026-12-22T00:00:00Z",
              "business_service": "Order analytics",
              "minimum_window_output": 43
            },
            "kind": "policy",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "86cbd3c40b4b7bbec939b46d2810d0ddda39db9ff5f4af6c415b52985e21d367",
            "sanitized_sha256": "362ea36b51e1ce6cd3350e98cc96d722317b7fd50d999a42891f091c71776bf4"
          },
          {
            "ref": "requirements.json#/facts/0",
            "data": {
              "id": "f1",
              "role": "required",
              "value": "epoch-7",
              "check_id": "c1",
              "attribute": "cache_epoch",
              "component": "process/n8a",
              "effective_at": "2026-12-22T07:30:00Z",
              "execution_id": "r1"
            },
            "kind": "fact",
            "path": "requirements.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "configuration",
            "original_sha256": "b941674ee2a1a8a597bf714ade26410679d4b01053d52c562c967425a757474e",
            "sanitized_sha256": "3efd7438406ce20354d683f198d65ccdc818b2dd9b7707897126947f7db92201"
          },
          {
            "ref": "requirements.json#/facts/1",
            "data": {
              "id": "f2",
              "role": "required",
              "value": "epoch-7",
              "check_id": "c2",
              "attribute": "cache_epoch",
              "component": "process/n8a",
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "fact",
            "path": "requirements.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "configuration",
            "original_sha256": "b941674ee2a1a8a597bf714ade26410679d4b01053d52c562c967425a757474e",
            "sanitized_sha256": "3efd7438406ce20354d683f198d65ccdc818b2dd9b7707897126947f7db92201"
          },
          {
            "ref": "requirements.json#/facts/2",
            "data": {
              "id": "f3",
              "role": "required",
              "value": true,
              "check_id": "c3",
              "attribute": "service_reachable",
              "component": "process/n8a",
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "fact",
            "path": "requirements.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "configuration",
            "original_sha256": "b941674ee2a1a8a597bf714ade26410679d4b01053d52c562c967425a757474e",
            "sanitized_sha256": "3efd7438406ce20354d683f198d65ccdc818b2dd9b7707897126947f7db92201"
          },
          {
            "ref": "observations.json#/facts/0",
            "data": {
              "id": "f1",
              "role": "actual",
              "value": "epoch-7",
              "check_id": "c1",
              "attribute": "cache_epoch",
              "component": "service/n8d",
              "applies_to": "process/n8a",
              "effective_at": "2026-12-22T07:30:00Z",
              "execution_id": "r1"
            },
            "kind": "fact",
            "path": "observations.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "a8bd8b1dd357f57668e196a4264593b6249a34c9efc63f8ec5cdeda3222e48e6",
            "sanitized_sha256": "769c15efc56db63246b8bd68df2ef16094fc4f514d9225eb7dc862a7cda326bd"
          },
          {
            "ref": "observations.json#/facts/1",
            "data": {
              "id": "f2",
              "role": "actual",
              "value": "epoch-7",
              "check_id": "c2",
              "attribute": "cache_epoch",
              "component": "service/n8d",
              "applies_to": "process/n8a",
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "fact",
            "path": "observations.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "a8bd8b1dd357f57668e196a4264593b6249a34c9efc63f8ec5cdeda3222e48e6",
            "sanitized_sha256": "769c15efc56db63246b8bd68df2ef16094fc4f514d9225eb7dc862a7cda326bd"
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
      "retrieved_at": "2026-12-24 09:07:41.116008+00:00",
      "response_sha256": "1db25e79cfc954b0999ffca75cdf6477d6e5e8fa4e02f584735007d4a9c75ab5",
      "investigation_id": "ref-0007"
    },
    {
      "seq": 3,
      "call_id": "ref-0008",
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
              "component": "process/n8a",
              "effective_at": "2026-12-22T07:59:00Z",
              "execution_id": "r2"
            },
            "kind": "fact",
            "path": "observations.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "a8bd8b1dd357f57668e196a4264593b6249a34c9efc63f8ec5cdeda3222e48e6",
            "sanitized_sha256": "769c15efc56db63246b8bd68df2ef16094fc4f514d9225eb7dc862a7cda326bd"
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
      "retrieved_at": "2026-12-24 09:07:41.125047+00:00",
      "response_sha256": "4e343ec969ad8d6f7c8c6f215a92ff026a6bff023b6a6ec537d1ec171e89ab29",
      "investigation_id": "ref-0007"
    }
  ],
  "input_sha256": "5871b7806751000f2636297699ec1c43fff39a066f0a67eb9d172c1f38b508f1",
  "execution_mode": "live",
  "schema_version": "imported-report-1",
  "investigation_id": "ref-0007",
  "missing_evidence": [
    "invalid_draft"
  ],
  "termination_code": "invalid_draft"
}
```
