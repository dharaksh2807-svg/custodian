"""Enrolled-owner imported qualification and private immutable-result export."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import secrets
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

from custodian.agent.budget import Budget, BudgetStop
from custodian.agent.execution import Execution
from custodian.config import Settings
from custodian.db.imported import ImportedStore
from custodian.db.metadata import Metadata
from custodian.evidence.ledger import digest
from custodian.monitor.coordinator import run_once
from custodian.portable import inspect_bundle


def export_result(meta: Metadata, job: Any, output: Path) -> dict[str, Any]:
    """Export only the completed job selected by the authorized caller."""
    with meta.connect() as conn:
        conn.read_only = True
        result = conn.execute(
            "SELECT result,result_sha256 FROM app.imported_results WHERE investigation_id=%s",
            (job,),
        ).fetchone()
        if result is None or digest(result["result"]) != result["result_sha256"]:
            raise ValueError("qualification_result_integrity")
        tools = conn.execute(
            "SELECT * FROM app.imported_tool_calls WHERE investigation_id=%s ORDER BY seq", (job,)
        ).fetchall()
        if any(digest(row["response"]) != row["response_sha256"] for row in tools):
            raise ValueError("qualification_capture_integrity")
        trace = conn.execute(
            "SELECT * FROM app.investigation_events WHERE investigation_id=%s ORDER BY seq", (job,)
        ).fetchall()
        provider = conn.execute(
            "SELECT q.*,r.status,r.error_code,r.input_tokens,r.output_tokens,r.total_tokens,"
            "r.safe_response FROM app.provider_requests q LEFT JOIN app.provider_results r "
            "USING(request_id) WHERE q.investigation_id=%s ORDER BY q.requested_at",
            (job,),
        ).fetchall()
        provenance = conn.execute(
            "SELECT target,action,details FROM app.audit_events WHERE investigation_id=%s "
            "AND action IN ('imported_model_output','imported_translation') ORDER BY audit_id",
            (job,),
        ).fetchall()
    for row in provenance:
        details = row["details"]
        if (
            digest({key: value for key, value in details.items() if key != "sha256"})
            != details["sha256"]
        ):
            raise ValueError("qualification_provenance_integrity")
        if (
            row["action"] == "imported_translation"
            and digest(details["translated_draft"]) != details["translated_sha256"]
        ):
            raise ValueError("qualification_translation_integrity")
    report = result["result"]
    files = {
        "report.json": report,
        "trace.json": {"investigation": meta.status(job), "tools": tools, "trace": trace},
        "provenance.json": provenance,
        "usage.json": {"usage": report["usage"], "provider_operations": provider},
    }
    manifest = {}
    for name, value in files.items():
        data = json.dumps(value, indent=2, default=str, allow_nan=False) + "\n"
        with os.fdopen(
            os.open(output / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
        ) as stream:
            stream.write(data)
        manifest[name] = hashlib.sha256(data.encode()).hexdigest()
    summary = (
        f"CUSTODIAN imported investigation {job}\n{report['outcome']}\n"
        f"Host confidence {report['confidence']['score']}/100\n"
        "Read-only advisory result. Confidence is an uncalibrated heuristic.\n\n"
        + json.dumps(report, indent=2, default=str)
        + "\n"
    )
    with os.fdopen(
        os.open(output / "report.txt", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
    ) as stream:
        stream.write(summary)
    manifest["report.txt"] = hashlib.sha256(summary.encode()).hexdigest()
    receipt = {
        "investigation_id": str(job),
        "result_sha256": result["result_sha256"],
        "files": manifest,
    }
    with os.fdopen(
        os.open(output / "manifest.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
    ) as stream:
        json.dump(receipt, stream, indent=2)
    return receipt


async def investigate(settings: Settings, args: argparse.Namespace) -> dict[str, Any]:
    meta = Metadata(settings)
    execution = Execution.resolve(
        meta, "owner_development", args.credential_profile, provider_id=args.provider
    )
    capacity = Budget(settings, execution).summary(provider_id=args.provider)
    if capacity["available"] < 3 or not (
        capacity["capacity_snapshot_current"] or capacity["machine_verification_current"]
    ):
        raise BudgetStop("insufficient_verified_provider_capacity")
    bundle = inspect_bundle(args.root, args.manifest)
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    session, key, now = uuid4(), uuid4(), datetime.now(UTC)
    with meta.connect() as conn:
        conn.execute(
            "INSERT INTO app.investigation_sessions "
            "(session_id,token_sha256,client_sha256,created_at,expires_at) VALUES(%s,%s,%s,%s,%s)",
            (
                session,
                hashlib.sha256(secrets.token_bytes(32)).hexdigest(),
                hashlib.sha256(b"enrolled-owner-qualification").hexdigest(),
                now,
                now + timedelta(hours=24),
            ),
        )
    job = ImportedStore(settings).enqueue(
        session,
        bundle,
        key,
        kind="custom",
        execution=execution,
        owner_qualification=args.qualification == "development",
        independent_evaluation=args.qualification == "independent",
        recovery_qualification=args.qualification == "recovery",
    )
    print(json.dumps({"started": str(job), "idempotency_key": str(key)}), flush=True)
    await run_once(settings, job, execution=execution)
    return export_result(meta, job, args.output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--manifest", default="bundle.json")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--provider", choices=["gemini", "groq"], required=True)
    parser.add_argument("--credential-profile", default="default")
    parser.add_argument(
        "--qualification", choices=["development", "recovery", "independent"], required=True
    )
    parser.add_argument("--max-requests", type=int, choices=range(3, 9), default=8)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if not args.live:
        parser.error("--live is required for genuine owner qualification")
    settings = Settings(
        provider_mode="live", default_provider=args.provider, job_max_requests=args.max_requests
    )
    print(json.dumps(asyncio.run(investigate(settings, args))), flush=True)


if __name__ == "__main__":
    main()
