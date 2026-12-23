"""Read-only exports of owner-ingested immutable portable investigations."""

from __future__ import annotations

import hmac
import json
from typing import Annotated, Any
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse

from custodian.config import Settings, get_settings
from custodian.db.metadata import InvestigationError, Metadata
from custodian.evidence.ledger import digest

SettingsDep = Annotated[Settings, Depends(get_settings)]


def owner_reports(request: Request, settings: SettingsDep) -> None:
    """Historical imports predate session ownership and require operator authority remotely."""
    if settings.app_env in {"local", "test"} and settings.operator_token is None:
        return
    token = settings.operator_token
    if token is None or not hmac.compare_digest(
        request.headers.get("X-Operator-Token", "").encode(), token.get_secret_value().encode()
    ):
        raise HTTPException(403, "Operator authorization required for historical portable reports.")


router = APIRouter(
    prefix="/api/v1/portable", tags=["portable"], dependencies=[Depends(owner_reports)]
)


@router.get("")
def cases(settings: SettingsDep) -> dict[str, Any]:
    try:
        with Metadata(settings).connect() as conn:
            conn.read_only = True
            rows = conn.execute("""SELECT case_id,created_at,result->>'outcome' AS outcome,
                result->>'provenance' AS provenance,result->>'playbook' AS playbook
                FROM app.portable_cases ORDER BY created_at DESC,case_id LIMIT 50""").fetchall()
        return {"items": rows}
    except (psycopg.Error, InvestigationError) as error:
        raise HTTPException(503, "Portable evidence unavailable") from error


@router.get("/{case_id}")
def report(case_id: UUID, settings: SettingsDep) -> dict[str, Any]:
    try:
        with Metadata(settings).connect() as conn:
            conn.read_only = True
            row = conn.execute(
                "SELECT * FROM app.portable_cases WHERE case_id=%s", (case_id,)
            ).fetchone()
    except (psycopg.Error, InvestigationError) as error:
        raise HTTPException(503, "Portable evidence unavailable") from error
    if row is None:
        raise HTTPException(404, "Portable case unavailable")
    if digest(row["result"]) != row["result_sha256"]:
        raise HTTPException(503, "Portable evidence integrity unavailable")
    return dict(row["result"])


@router.get("/{case_id}/report.txt", response_class=PlainTextResponse)
def readable(case_id: UUID, settings: SettingsDep) -> str:
    value = report(case_id, settings)
    return "CUSTODIAN — portable snapshot assessment\n\n" + json.dumps(value, indent=2)


@router.get("/{case_id}/trace")
def trace(case_id: UUID, settings: SettingsDep) -> dict[str, Any]:
    value = report(case_id, settings)
    return {
        "case_id": str(case_id),
        "execution_mode": value.get("execution_mode"),
        "trace": value.get("trace", []),
    }
