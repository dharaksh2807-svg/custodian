"""Session-scoped judge admission. Public samples grant no import or operator authority."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, Literal, cast
from uuid import UUID, uuid4

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, ConfigDict, ValidationError

from custodian.agent.budget import Budget
from custodian.agent.execution import Execution
from custodian.agent.imported import SnapshotSource
from custodian.api.incident_import import (
    MAX_REQUEST,
    ROOT,
    SLOT,
    ImportEnvelope,
    authorize,
    staged_envelope,
)
from custodian.config import Settings, get_settings
from custodian.db.imported import ImportedStore
from custodian.db.metadata import QUEUE_LOCK, InvestigationError, Metadata
from custodian.evidence.ledger import digest
from custodian.monitor.service import safe_json
from custodian.portable import inspect_bundle

router = APIRouter(prefix="/api/v1/judge", tags=["judge workspace"])
SettingsDep = Annotated[Settings, Depends(get_settings)]
COOKIE = "custodian_judge_session"
SAMPLES = {
    "sample-01": "Recent processing windows produced no downstream output",
    "sample-02": "Cache misses increased during a recent observation window",
}


def same_origin(request: Request) -> None:
    if request.headers.get("sec-fetch-site") == "cross-site":
        raise HTTPException(403, "Use the same-origin judge workspace.")
    if request.headers.get("origin") not in (None, str(request.base_url).rstrip("/")):
        raise HTTPException(403, "Use the same-origin judge workspace.")


def session(request: Request, settings: Settings) -> UUID:
    same_origin(request)
    token = request.cookies.get(COOKIE, "")
    if not 32 <= len(token) <= 128:
        raise HTTPException(403, "Open the judge workspace to establish a session.")
    try:
        with Metadata(settings).connect() as conn:
            conn.read_only = True
            row = conn.execute(
                "SELECT session_id FROM app.investigation_sessions "
                "WHERE token_sha256=%s AND expires_at>clock_timestamp()",
                (hashlib.sha256(token.encode()).hexdigest(),),
            ).fetchone()
    except (psycopg.Error, InvestigationError):
        raise HTTPException(503, "Judge session storage unavailable.") from None
    if not row:
        raise HTTPException(403, "Judge session expired. Reopen the workspace.")
    return UUID(str(row["session_id"]))


@router.get("/workspace")
def workspace(request: Request, response: Response, settings: SettingsDep) -> dict[str, Any]:
    same_origin(request)
    if not settings.custodian_meta_dsn:
        raise HTTPException(503, "Judge session storage unavailable.")
    try:
        identifier = session(request, settings)
    except HTTPException as error:
        if error.status_code != 403:
            raise
        secret = settings.portable_import_token
        if not secret or len(secret.get_secret_value()) < 32:
            raise HTTPException(503, "Judge admission is not configured on this server.") from None
        client = request.client.host if request.client else "unknown"
        client_hash = hmac.new(
            secret.get_secret_value().encode(), client.encode(), hashlib.sha256
        ).hexdigest()
        token, identifier = secrets.token_urlsafe(32), uuid4()
        now = datetime.now(UTC)
        with Metadata(settings).connect() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (QUEUE_LOCK,))
            count = conn.execute(
                "SELECT count(*) FILTER (WHERE client_sha256=%s) AS n,count(*) AS total "
                "FROM app.investigation_sessions "
                "WHERE created_at>clock_timestamp()-interval '24 hours'",
                (client_hash,),
            ).fetchone()
            assert count is not None
            if count["n"] >= 4 or count["total"] >= 256:
                raise HTTPException(
                    429, "Session admission limit reached. Retry after the daily window."
                ) from None
            conn.execute(
                "INSERT INTO app.investigation_sessions "
                "(session_id,token_sha256,client_sha256,created_at,expires_at) "
                "VALUES(%s,%s,%s,%s,%s)",
                (
                    identifier,
                    hashlib.sha256(token.encode()).hexdigest(),
                    client_hash,
                    now,
                    now + timedelta(hours=24),
                ),
            )
        response.set_cookie(
            COOKIE,
            token,
            max_age=86400,
            path="/api/v1/judge",
            secure=request.url.scheme == "https",
            httponly=True,
            samesite="strict",
        )
    response.headers["Cache-Control"] = "private, no-store"
    return {
        "samples": [{"id": key, "description": value} for key, value in SAMPLES.items()],
        "provider_mode": settings.provider_mode,
        "session_limit": 2,
        "session_established": bool(identifier),
    }


def live_admission(settings: Settings) -> None:
    if settings.provider_fallback_enabled:
        raise HTTPException(
            503, "Snapshot admission requires a qualified single-provider execution."
        )
    if settings.provider_mode != "live" or not settings.is_provider_configured(
        settings.default_provider
    ):
        raise HTTPException(503, "Live investigation is not enabled on this server.")
    try:
        meta = Metadata(settings)
        execution = Execution.resolve(meta, provider_id=settings.default_provider)
        capacity = Budget(settings, execution).summary()
    except (ValueError, psycopg.Error):
        raise HTTPException(503, "Provider admission is unavailable.") from None
    if (
        not (
            capacity["capacity_snapshot_current"]
            or capacity.get("machine_verification_current", False)
        )
        or capacity["available"] < 3
    ):
        raise HTTPException(
            503, "Fresh verified provider capacity is required outside protected reserves."
        )


class SampleStart(BaseModel):
    model_config = ConfigDict(extra="forbid")
    idempotency_key: UUID


class CustomStart(SampleStart):
    incident: ImportEnvelope


@router.post("/validate")
async def validate(request: Request, settings: SettingsDep) -> dict[str, Any]:
    authorize(request, settings)
    session(request, settings)
    if not SLOT.acquire(blocking=False):
        raise HTTPException(409, "Another upload is being admitted.")
    try:
        try:
            envelope = ImportEnvelope.model_validate_json(await body(request, MAX_REQUEST))
            with staged_envelope(envelope) as root:
                bundle = inspect_bundle(root, "bundle.json")
            SnapshotSource(bundle)
        except (ValueError, RecursionError, OSError):
            raise HTTPException(422, "Invalid incident structure or evidence digest.") from None
        return {"validated": True, "provider_requests": 0, "evidence": bundle}
    finally:
        SLOT.release()


async def body(request: Request, ceiling: int) -> bytes:
    data = bytearray()
    try:
        async with asyncio.timeout(10):
            async for chunk in request.stream():
                data.extend(chunk)
                if len(data) > ceiling:
                    raise HTTPException(413, "Incident request exceeds the transport limit.")
    except TimeoutError:
        raise HTTPException(408, "Incident upload timed out.") from None
    return bytes(data)


def admit(
    identifier: UUID, envelope: ImportEnvelope, key: UUID, kind: str, settings: Settings
) -> dict[str, Any]:
    try:
        with staged_envelope(envelope) as root:
            bundle = inspect_bundle(root, "bundle.json")
        job = ImportedStore(settings).enqueue(identifier, bundle, key, kind=kind)
    except InvestigationError as error:
        code = str(error)
        raise HTTPException(429 if code == "session_budget" else 409, code) from None
    except (ValueError, RecursionError, OSError):
        raise HTTPException(
            422, "Invalid incident structure, source binding or evidence digest."
        ) from None
    return {"investigation_id": job, "state": "queued", "origin": "imported_snapshot"}


@router.post("/samples/{name}", status_code=202)
async def sample_start(
    name: Literal["sample-01", "sample-02"], request: Request, settings: SettingsDep
) -> dict[str, Any]:
    identifier = session(request, settings)
    live_admission(settings)
    try:
        payload = SampleStart.model_validate_json(await body(request, 1024))
    except ValidationError:
        raise HTTPException(422, "An idempotency_key UUID is required.") from None
    root = ROOT / "examples/portable" / name
    manifest = json.loads((root / "bundle.json").read_text())
    envelope = ImportEnvelope.model_validate(
        {
            "schema_version": "custodian-import-1",
            "manifest": manifest,
            "files": {f["path"]: (root / f["path"]).read_text() for f in manifest["files"]},
        }
    )
    return await asyncio.to_thread(
        admit, identifier, envelope, payload.idempotency_key, "sample", settings
    )


@router.post("/import", status_code=202)
async def custom_start(request: Request, settings: SettingsDep) -> dict[str, Any]:
    authorize(request, settings)
    identifier = session(request, settings)
    live_admission(settings)
    if not SLOT.acquire(blocking=False):
        raise HTTPException(409, "Another upload is being admitted.")
    try:
        try:
            payload = CustomStart.model_validate_json(await body(request, MAX_REQUEST))
        except (ValidationError, RecursionError):
            raise HTTPException(
                422, "Supply an idempotency_key and a supported incident envelope."
            ) from None
        return await asyncio.to_thread(
            admit, identifier, payload.incident, payload.idempotency_key, "custom", settings
        )
    finally:
        SLOT.release()


def exported(request: Request, settings: Settings, job: UUID) -> dict[str, Any]:
    identifier = session(request, settings)
    with Metadata(settings).connect() as conn:
        conn.read_only = True
        owner = conn.execute(
            "SELECT j.investigation_id,j.state,j.termination_code,j.model_id,"
            "j.prompt_version,j.provider_mode,j.request_count,j.tool_count,"
            "j.queued_at,j.start_at,j.end_at,j.wall_ms FROM app.investigations j "
            "JOIN app.imported_investigations p USING(investigation_id) "
            "WHERE p.investigation_id=%s AND p.session_id=%s",
            (job, identifier),
        ).fetchone()
        if not owner:
            raise HTTPException(404, "Investigation unavailable in this session.")
        result = conn.execute(
            "SELECT result,result_sha256 FROM app.imported_results WHERE investigation_id=%s",
            (job,),
        ).fetchone()
        calls = conn.execute(
            "SELECT * FROM app.imported_tool_calls WHERE investigation_id=%s ORDER BY seq", (job,)
        ).fetchall()
        trace = conn.execute(
            "SELECT occurred_at,event_type,safe_payload,seq FROM app.investigation_events "
            "WHERE investigation_id=%s ORDER BY seq",
            (job,),
        ).fetchall()
        provider = conn.execute(
            "SELECT q.request_id,q.operation,q.provider_id,q.model_id,q.requested_at,"
            "r.status,r.error_code,r.input_tokens,r.output_tokens,r.total_tokens,r.usage_kind "
            "FROM app.provider_requests q LEFT JOIN app.provider_results r USING(request_id) "
            "WHERE q.investigation_id=%s ORDER BY q.requested_at,q.request_id",
            (job,),
        ).fetchall()
        outputs = conn.execute(
            "SELECT details FROM app.audit_events WHERE investigation_id=%s "
            "AND action='imported_model_output' ORDER BY audit_id",
            (job,),
        ).fetchall()
        translations = conn.execute(
            "SELECT audit_id,details FROM app.audit_events WHERE investigation_id=%s "
            "AND action='imported_translation' ORDER BY audit_id",
            (job,),
        ).fetchall()
    if result and digest(result["result"]) != result["result_sha256"]:
        raise HTTPException(503, "Investigation result integrity failed.")
    if any(digest(c["response"]) != c["response_sha256"] for c in calls):
        raise HTTPException(503, "Investigation capture integrity failed.")
    if any(
        digest({k: v for k, v in x["details"].items() if k != "sha256"}) != x["details"]["sha256"]
        for x in outputs
    ):
        raise HTTPException(503, "Investigation model provenance integrity failed.")
    if any(
        digest({k: v for k, v in x["details"].items() if k != "sha256"}) != x["details"]["sha256"]
        or digest(x["details"]["translated_draft"]) != x["details"]["translated_sha256"]
        for x in translations
    ):
        raise HTTPException(503, "Investigation translation integrity failed.")
    return cast(
        dict[str, Any],
        safe_json(
            {
                "investigation": owner,
                "report": result["result"] if result else None,
                "verification_sha256": result["result_sha256"] if result else None,
                "tools": calls,
                "trace": trace,
                "provider": provider,
                "model_outputs": outputs,
                "translations": translations,
            }
        ),
    )


@router.get("/investigations")
def history(request: Request, response: Response, settings: SettingsDep) -> dict[str, Any]:
    identifier = session(request, settings)
    with Metadata(settings).connect() as conn:
        conn.read_only = True
        rows = conn.execute(
            "SELECT j.investigation_id,j.state,j.queued_at,p.admission_kind "
            "FROM app.investigations j JOIN app.imported_investigations p USING(investigation_id) "
            "WHERE p.session_id=%s ORDER BY j.queued_at DESC LIMIT 20",
            (identifier,),
        ).fetchall()
    response.headers["Cache-Control"] = "private, no-store"
    return {"items": safe_json(rows)}


@router.get("/investigations/{job}")
def status(
    job: UUID, request: Request, response: Response, settings: SettingsDep
) -> dict[str, Any]:
    response.headers["Cache-Control"] = "private, no-store"
    return exported(request, settings, job)


@router.get("/investigations/{job}/report.txt", response_class=PlainTextResponse)
def readable(job: UUID, request: Request, response: Response, settings: SettingsDep) -> str:
    response.headers["Cache-Control"] = "private, no-store"
    value = exported(request, settings, job)
    report = value["report"]
    if not report:
        return f"CUSTODIAN — investigation {value['investigation']['state']}"
    root = report["root_cause"]
    summary = [
        "CUSTODIAN — imported snapshot investigation",
        report["outcome"],
        f"Host confidence {report['confidence']['score']}/100",
    ]
    if root:
        summary += [
            f"Origin {root['component']}",
            f"Observed failure {root['observed_failure_component']}",
            f"{root['attribute']} expected {root['expected']!r}, observed {root['observed']!r}",
            f"Evidence {root['evidence_ref']}",
        ]
    summary += [
        "Missing evidence " + ", ".join(report["missing_evidence"]),
        "Read-only advisory result. Confidence is an uncalibrated heuristic.",
        "",
        "Full evidence and verification",
        json.dumps(report, indent=2),
    ]
    return "\n".join(summary)


@router.get("/investigations/{job}/trace")
def trace(job: UUID, request: Request, response: Response, settings: SettingsDep) -> dict[str, Any]:
    response.headers["Cache-Control"] = "private, no-store"
    value = exported(request, settings, job)
    return {
        key: value[key] for key in ("investigation", "tools", "trace", "provider", "translations")
    }


@router.post("/investigations/{job}/cancel")
def cancel(job: UUID, request: Request, settings: SettingsDep) -> dict[str, Any]:
    exported(request, settings, job)
    Metadata(settings).cancel(job)
    return {"investigation_id": job, "cancel_requested": True}
