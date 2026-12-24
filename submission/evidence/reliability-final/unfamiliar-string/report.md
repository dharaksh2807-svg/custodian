# Retained unfamiliar-string witness

Retained genuine provider-backed development witness. This export preserves the original failed or inconclusive result. No new provider operation was executed for this projection.

UUIDs consistently pseudonymized per case. Credentials, account/scope/session identifiers and network/local-user paths removed. Original digests identify private source bytes. Public bytes have separate SHA256SUMS.

The original result is separate from the corrected offline replay in the parent index. Confidence is an uncalibrated evidence-strength heuristic.

[Machine-readable report](report.json) · [Actual tool and public diagnostic trace](trace.json)

## Recorded result

- Outcome **inconclusive**
- Host evidence-strength score **0/100**
- Termination `verification_inconclusive`
- Root cause unselected

### Recorded evidence gaps

- A valid comparison binding with an appropriate predicate (e.g., equal) for the cache_epoch attribute is missing.
- model_cause_not_qualified

### Complete projected report

```json
{
  "usage": {
    "model_id": "openai/gpt-oss-120b",
    "latency_ms": 178920,
    "tool_count": 3,
    "input_tokens": 10648,
    "total_tokens": 11636,
    "output_tokens": 988,
    "request_count": 3
  },
  "claims": [
    {
      "field": "observed",
      "state": "verified",
      "value": "epoch-7",
      "record": "records.json#/checks/0",
      "source": "records.json",
      "relation": "context",
      "original_sha256": "80c05c502224dc1dc983dd3ea2c77589a3d95aabd712ce9641d9c1c00ed3d819",
      "sanitized_sha256": "131ebae9397430cb19cbfd7ea619d4f89850e95e6ca7211d04290b53c88bb2ba"
    },
    {
      "field": "observed",
      "state": "verified",
      "value": "epoch-6",
      "record": "records.json#/checks/1",
      "source": "records.json",
      "relation": "context",
      "original_sha256": "80c05c502224dc1dc983dd3ea2c77589a3d95aabd712ce9641d9c1c00ed3d819",
      "sanitized_sha256": "131ebae9397430cb19cbfd7ea619d4f89850e95e6ca7211d04290b53c88bb2ba"
    },
    {
      "field": "observed",
      "state": "verified",
      "value": true,
      "record": "records.json#/checks/2",
      "source": "records.json",
      "relation": "context",
      "original_sha256": "80c05c502224dc1dc983dd3ea2c77589a3d95aabd712ce9641d9c1c00ed3d819",
      "sanitized_sha256": "131ebae9397430cb19cbfd7ea619d4f89850e95e6ca7211d04290b53c88bb2ba"
    }
  ],
  "impact": {
    "input": 43,
    "owner": "data-operations",
    "output": 0,
    "rejected": 43,
    "sla_breach": true,
    "window_end": "2026-12-22T08:01:00+00:00",
    "window_start": "2026-12-22T08:00:00+00:00",
    "policy_source": "records.json",
    "business_service": "Order analytics",
    "potential_downstream": [
      "view/n8b"
    ],
    "first_affected_limitation": "Earliest captured failed execution. Prior causal failures may be unobserved.",
    "observed_affected_components": [
      "view/n8b"
    ],
    "first_observed_failed_component": "process/n8a"
  },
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
    "score": 0,
    "breakdown": {
      "kind": "heuristic",
      "selection": "supported_candidate",
      "candidates": [
        {
          "key": "candidate_0",
          "raw": 100,
          "band": "high",
          "caps": [],
          "score": 100,
          "missing": [],
          "eligible": true,
          "disqualified": false,
          "contributions": [
            [
              "M",
              30
            ],
            [
              "T",
              20
            ],
            [
              "D",
              15
            ],
            [
              "S",
              20
            ],
            [
              "A",
              15
            ],
            [
              "C",
              0
            ],
            [
              "U",
              0
            ]
          ],
          "policy_sha256": "4cb3bcc7cb7ff11dac0d74c932d5e2d5f66976af09e3baeebfe087e1f3fc70b7",
          "blocking_gates": [],
          "policy_version": "confidence-h2-v1"
        }
      ],
      "scoring_policy": {
        "margin": 15,
        "version": "confidence-h2-v1",
        "high_band": 80,
        "threshold": 70,
        "medium_band": 60,
        "mechanism_cap": 49,
        "incomplete_cap": 69,
        "missing_penalty": 15,
        "temporal_weight": 20,
        "mechanism_weight": 30,
        "dependency_weight": 15,
        "alternative_weight": 15,
        "corroboration_weight": 20,
        "contradiction_penalty": 25
      },
      "scoring_policy_sha256": "4cb3bcc7cb7ff11dac0d74c932d5e2d5f66976af09e3baeebfe087e1f3fc70b7"
    }
  },
  "root_cause": null,
  "tool_calls": [
    {
      "seq": 1,
      "call_id": "ref-0008",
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
            "original_sha256": "80c05c502224dc1dc983dd3ea2c77589a3d95aabd712ce9641d9c1c00ed3d819",
            "sanitized_sha256": "131ebae9397430cb19cbfd7ea619d4f89850e95e6ca7211d04290b53c88bb2ba"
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
            "security_flags": [
              "possible_prompt_injection"
            ],
            "original_sha256": "3208e78c979838495882e4f649049e27ab1096a94511c89b6fa5fc7a4e3035ae",
            "sanitized_sha256": "84c01ba9cc43f65fbfbf8d64125ec99a4f82c96c824622ac02d2584b6fe2447d"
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
            "original_sha256": "f7d05306a8e9956d09a17f717d3bce1a8f71bd05a010aaca10e2acb4df368256",
            "sanitized_sha256": "134e7db5b5dd25ee75ad0137d37fea6f2a93cedb76219725e3a61353151af0a9"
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
      "retrieved_at": "2026-12-24 09:02:40.558077+00:00",
      "response_sha256": "19585901c562604b473ca252ca385653c4deb5a14aedc29b92660969eb14c8fe",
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
            "original_sha256": "80c05c502224dc1dc983dd3ea2c77589a3d95aabd712ce9641d9c1c00ed3d819",
            "sanitized_sha256": "131ebae9397430cb19cbfd7ea619d4f89850e95e6ca7211d04290b53c88bb2ba"
          },
          {
            "ref": "records.json#/checks/1",
            "data": {
              "id": "c2",
              "kind": "configuration",
              "failed": 43,
              "expected": "epoch-7",
              "observed": "epoch-6",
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
            "original_sha256": "80c05c502224dc1dc983dd3ea2c77589a3d95aabd712ce9641d9c1c00ed3d819",
            "sanitized_sha256": "131ebae9397430cb19cbfd7ea619d4f89850e95e6ca7211d04290b53c88bb2ba"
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
            "original_sha256": "80c05c502224dc1dc983dd3ea2c77589a3d95aabd712ce9641d9c1c00ed3d819",
            "sanitized_sha256": "131ebae9397430cb19cbfd7ea619d4f89850e95e6ca7211d04290b53c88bb2ba"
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
            "original_sha256": "80c05c502224dc1dc983dd3ea2c77589a3d95aabd712ce9641d9c1c00ed3d819",
            "sanitized_sha256": "131ebae9397430cb19cbfd7ea619d4f89850e95e6ca7211d04290b53c88bb2ba"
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
              "component": "process/n8a",
              "blocked_by": null
            },
            "kind": "execution",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "80c05c502224dc1dc983dd3ea2c77589a3d95aabd712ce9641d9c1c00ed3d819",
            "sanitized_sha256": "131ebae9397430cb19cbfd7ea619d4f89850e95e6ca7211d04290b53c88bb2ba"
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
              "component": "view/n8b",
              "blocked_by": "r2"
            },
            "kind": "execution",
            "path": "records.json",
            "observed_at": "2026-12-22T08:02:00+00:00",
            "snapshot_kind": "telemetry",
            "original_sha256": "80c05c502224dc1dc983dd3ea2c77589a3d95aabd712ce9641d9c1c00ed3d819",
            "sanitized_sha256": "131ebae9397430cb19cbfd7ea619d4f89850e95e6ca7211d04290b53c88bb2ba"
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
            "original_sha256": "80c05c502224dc1dc983dd3ea2c77589a3d95aabd712ce9641d9c1c00ed3d819",
            "sanitized_sha256": "131ebae9397430cb19cbfd7ea619d4f89850e95e6ca7211d04290b53c88bb2ba"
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
            "original_sha256": "80c05c502224dc1dc983dd3ea2c77589a3d95aabd712ce9641d9c1c00ed3d819",
            "sanitized_sha256": "131ebae9397430cb19cbfd7ea619d4f89850e95e6ca7211d04290b53c88bb2ba"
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
            "original_sha256": "80c05c502224dc1dc983dd3ea2c77589a3d95aabd712ce9641d9c1c00ed3d819",
            "sanitized_sha256": "131ebae9397430cb19cbfd7ea619d4f89850e95e6ca7211d04290b53c88bb2ba"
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
            "original_sha256": "80c05c502224dc1dc983dd3ea2c77589a3d95aabd712ce9641d9c1c00ed3d819",
            "sanitized_sha256": "131ebae9397430cb19cbfd7ea619d4f89850e95e6ca7211d04290b53c88bb2ba"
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
            "original_sha256": "f7d05306a8e9956d09a17f717d3bce1a8f71bd05a010aaca10e2acb4df368256",
            "sanitized_sha256": "134e7db5b5dd25ee75ad0137d37fea6f2a93cedb76219725e3a61353151af0a9"
          },
          {
            "ref": "observations.json#/facts/1",
            "data": {
              "id": "f2",
              "role": "actual",
              "value": "epoch-6",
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
            "original_sha256": "f7d05306a8e9956d09a17f717d3bce1a8f71bd05a010aaca10e2acb4df368256",
            "sanitized_sha256": "134e7db5b5dd25ee75ad0137d37fea6f2a93cedb76219725e3a61353151af0a9"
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
      "retrieved_at": "2026-12-24 09:02:40.597665+00:00",
      "response_sha256": "5abca4a888e95d23dd53ba898c96075dde29fff7136667372d90f0f9745cd74a",
      "investigation_id": "ref-0007"
    },
    {
      "seq": 3,
      "call_id": "ref-0009",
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
            "original_sha256": "f7d05306a8e9956d09a17f717d3bce1a8f71bd05a010aaca10e2acb4df368256",
            "sanitized_sha256": "134e7db5b5dd25ee75ad0137d37fea6f2a93cedb76219725e3a61353151af0a9"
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
      "retrieved_at": "2026-12-24 09:02:40.607710+00:00",
      "response_sha256": "8acb348400fe46f626300381ef24a9b9bf6b82a43d81216cda31632b0f48e616",
      "investigation_id": "ref-0007"
    }
  ],
  "limitations": [
    "Owner-supplied provenance is unverified independently.",
    "Only instrumented bound precondition failures are qualified.",
    "Arbitrary code behavior and deeper root causes require more evidence.",
    "Cloud-export telemetry does not establish direct cloud integration.",
    "Confidence is an uncalibrated host evidence-strength heuristic.",
    "Read-only advisory analysis ends at human review. No changes applied.",
    "Incompatible predicate prevents establishing a valid configuration mismatch comparison.",
    "No alternative mechanism with a passing check was supplied."
  ],
  "alternatives": [],
  "input_sha256": "2c31a1f4a49cbc75decce16cfc64fa6ebed3c97cc400f9d278d47d9e2503ff8f",
  "execution_mode": "live",
  "model_proposal": {
    "cause": null,
    "claims": [
      {
        "field": "observed",
        "record": "records.json#/checks/0",
        "relation": "context"
      },
      {
        "field": "observed",
        "record": "records.json#/checks/1",
        "relation": "context"
      },
      {
        "field": "observed",
        "record": "records.json#/checks/2",
        "relation": "context"
      }
    ],
    "outcome": "inconclusive",
    "summary": "Insufficient compatible evidence to identify a causal mechanism. The provided comparison uses an incompatible predicate (at_least) for scalar epoch values, and no valid alternative comparison can be constructed from the retrieved facts.",
    "mechanism": null,
    "comparisons": [],
    "limitations": [
      "Incompatible predicate prevents establishing a valid configuration mismatch comparison.",
      "No alternative mechanism with a passing check was supplied."
    ],
    "alternatives": [],
    "root_component": null,
    "missing_evidence": [
      "A valid comparison binding with an appropriate predicate (e.g., equal) for the cache_epoch attribute is missing."
    ]
  },
  "schema_version": "imported-report-1",
  "investigation_id": "ref-0007",
  "missing_evidence": [
    "A valid comparison binding with an appropriate predicate (e.g., equal) for the cache_epoch attribute is missing.",
    "model_cause_not_qualified"
  ],
  "termination_code": "verification_inconclusive",
  "causal_assessment": [
    {
      "state": "verified",
      "source": "records.json",
      "operands": {
        "check": "c2",
        "effect": [
          "r3"
        ],
        "rivals": [
          "c3"
        ],
        "control": [
          "r4"
        ],
        "baseline": [
          "r1"
        ],
        "execution": "r2"
      },
      "predicate": "bound_failed_precondition",
      "candidate_key": "candidate_0"
    }
  ],
  "retrieved_records": [
    "observations.json#/facts/0",
    "observations.json#/facts/1",
    "observations.json#/facts/2",
    "records.json#/checks/0",
    "records.json#/checks/1",
    "records.json#/checks/2",
    "records.json#/dependencies/0",
    "records.json#/dependencies/1",
    "records.json#/executions/0",
    "records.json#/executions/1",
    "records.json#/executions/2",
    "records.json#/executions/3",
    "records.json#/policies/0",
    "requirements.json#/facts/0",
    "requirements.json#/facts/1",
    "requirements.json#/facts/2"
  ],
  "mechanism_comparisons": [],
  "proposal_prose_verification": "unverified_public_rationale"
}
```
