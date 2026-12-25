"""Read-only snapshot source adapter. Native LogiFlow identities are never synthesized."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any, Literal, cast

from pydantic import BaseModel, ConfigDict, Field

from custodian.agent.imported_facts import Facts
from custodian.agent.tools import MAX_BYTES, canonical
from custodian.portable_workflow import Telemetry


class SnapshotQuery(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    operation: Literal["list_snapshots", "list_components", "read_snapshot", "get_records"]
    path: str | None = Field(default=None, max_length=240)
    component: str | None = Field(default=None, max_length=100)
    kind: Literal["check", "execution", "dependency", "policy", "fact"] | None = None
    offset: int = Field(
        default=0,
        ge=0,
        le=65536,
        description="Character offset for read_snapshot; row offset for get_records.",
    )


class SnapshotSource:
    """A pinned, sanitized bundle with exact file provenance and bounded tool results."""

    def __init__(self, bundle: dict[str, Any]):
        self.bundle = json.loads(canonical(bundle))
        self.files: dict[str, dict[str, Any]] = {}
        self.records: dict[str, dict[str, Any]] = {}
        for item in self.bundle["observations"]:
            if item["path"] in self.files:
                raise ValueError("duplicate_snapshot_path")
            if hashlib.sha256(item["content"].encode()).hexdigest() != item["sanitized_sha256"]:
                raise ValueError("snapshot_integrity")
            self.files[item["path"]] = item
            try:
                document = json.loads(item["content"])
            except ValueError:
                continue
            groups: tuple[tuple[str, str], ...]
            if isinstance(document, dict) and document.get("schema_version") == "portable-facts-1":
                facts = Facts.model_validate_json(item["content"])
                cutoff = min(
                    datetime.fromisoformat(item["observed_at"]),
                    datetime.fromisoformat(bundle["cutoff_at"]),
                )
                if any(f.effective_at > cutoff for f in facts.facts):
                    raise ValueError("mechanism_operand_after_cutoff")
                if any("[REDACTED]" in str(f.value) for f in facts.facts):
                    raise ValueError("redacted_mechanism_operand")
                groups = (("facts", "fact"),)
            elif (
                item["kind"] == "telemetry"
                and isinstance(document, dict)
                and document.get("schema_version") == "portable-telemetry-1"
            ):
                Telemetry.model_validate_json(item["content"])
                groups = (
                    ("checks", "check"),
                    ("executions", "execution"),
                    ("dependencies", "dependency"),
                    ("policies", "policy"),
                )
            else:
                continue
            for group, kind in groups:
                for index, record in enumerate(document.get(group, [])):
                    reference = f"{item['path']}#/{group}/{index}"
                    self.records[reference] = {
                        "ref": reference,
                        "kind": kind,
                        "path": item["path"],
                        "snapshot_kind": item["kind"],
                        "original_sha256": item["original_sha256"],
                        "sanitized_sha256": item["sanitized_sha256"],
                        "observed_at": item["observed_at"],
                        "data": record,
                    }

    def query(self, query: SnapshotQuery) -> dict[str, Any]:
        if query.operation == "read_snapshot":
            if (
                query.path not in self.files
                or query.component is not None
                or query.kind is not None
            ):
                raise ValueError("snapshot_query_scope")
            item = self.files[query.path]
            content = item["content"]
            if query.offset > len(content):
                raise ValueError("snapshot_query_scope")
            end = min(query.offset + 4096, len(content))
            while len(canonical(content[query.offset : end]).encode()) > MAX_BYTES - 2048:
                end = query.offset + (end - query.offset) // 2
            data = [
                {
                    key: value
                    for key, value in item.items()
                    if key not in ("security_flags", "content")
                }
                | {
                    "content": content[query.offset : end],
                    "offset": query.offset,
                    "next_offset": end if end < len(content) else None,
                    "complete_file": query.offset == 0 and end == len(content),
                }
            ]
        elif query.operation == "get_records":
            if query.path is not None and query.path not in self.files:
                raise ValueError("snapshot_query_scope")
            data = [
                record
                for record in self.records.values()
                if (query.path is None or record["path"] == query.path)
                and (query.kind is None or record["kind"] == query.kind)
                and (
                    query.component is None
                    or query.component
                    in (
                        record["data"].get("component"),
                        record["data"].get("upstream"),
                        record["data"].get("downstream"),
                    )
                )
            ]
        else:
            if query.offset or any(
                value is not None for value in (query.path, query.component, query.kind)
            ):
                raise ValueError("snapshot_query_scope")
            if query.operation == "list_snapshots":
                data = [
                    {key: value for key, value in item.items() if key != "content"}
                    for item in self.files.values()
                ]
            else:
                components = {
                    value
                    for record in self.records.values()
                    for key in ("component", "upstream", "downstream")
                    if isinstance(value := record["data"].get(key), str)
                }
                data = [{"component": value} for value in sorted(components)]
        # Whole records are retained or omitted. A partial response never proves absence.
        offset = query.offset if query.operation == "get_records" else 0
        if offset > len(data):
            raise ValueError("snapshot_query_scope")
        returned: list[dict[str, Any]] = []
        for record in data[offset:]:
            if len(canonical([*returned, record]).encode()) > MAX_BYTES - 512:
                break
            returned.append(record)
        partial = (
            offset > 0
            or len(returned) != len(data)
            or (query.operation == "read_snapshot" and not data[0]["complete_file"])
        )
        return cast(
            dict[str, Any],
            json.loads(
                canonical(
                    {
                        "origin": "imported_snapshot",
                        "authority": "read_only_snapshot",
                        "status": "partial" if partial else "complete",
                        "returned": len(returned),
                        "matched": len(data),
                        "next_offset": offset + len(returned)
                        if query.operation == "get_records" and offset + len(returned) < len(data)
                        else None,
                        "records": returned,
                    }
                )
            ),
        )
