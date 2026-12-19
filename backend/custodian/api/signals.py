"""Read-only signal listing for Phase 03. Investigation execution is a later gate."""

from __future__ import annotations

import base64
import binascii
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query
from psycopg.rows import dict_row

from custodian.api.schemas import Page, Severity, SignalClassification, SignalSummary
from custodian.config import Settings, get_settings

router = APIRouter(prefix="/api/v1", tags=["monitoring"])


@router.get("/signals", response_model=Page[SignalSummary])
def get_signals(
    settings: Annotated[Settings, Depends(get_settings)],
    classification: SignalClassification | None = None,
    severity: Severity | None = None,
    run_id: UUID | None = None,
    cursor: Annotated[str | None, Query(max_length=128)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> Page[SignalSummary]:
    if not settings.custodian_meta_dsn:
        raise HTTPException(503, "Metadata unavailable")
    before_at = before_id = None
    if cursor:
        try:
            decoded = base64.b64decode(cursor, altchars=b"-_", validate=True).decode("ascii")
            at, identifier = decoded.split("|")
            before_at, before_id = datetime.fromisoformat(at), UUID(identifier)
            if before_at.utcoffset() is None:
                raise ValueError("naive cursor")
        except (ValueError, binascii.Error, UnicodeError) as error:
            raise HTTPException(400, "Invalid signal cursor") from error
    try:
        with psycopg.connect(
            settings.custodian_meta_dsn.get_secret_value(), row_factory=dict_row, connect_timeout=2
        ) as conn:
            conn.read_only = True
            records = conn.execute(
                """SELECT signal_id,source_run_id,component_id,metric_name,
                window_start,window_end,observed,baseline,classification,severity,reason_code,
                created_at FROM app.signals
                WHERE (%s::text IS NULL OR classification=%s)
                AND (%s::text IS NULL OR severity=%s)
                AND (%s::uuid IS NULL OR source_run_id=%s)
                AND (%s::timestamptz IS NULL OR (created_at,signal_id)<(%s,%s))
                ORDER BY created_at DESC,signal_id DESC LIMIT %s""",
                (
                    classification,
                    classification,
                    severity,
                    severity,
                    run_id,
                    run_id,
                    before_at,
                    before_at,
                    before_id,
                    limit + 1,
                ),
            ).fetchall()
    except psycopg.Error as error:
        raise HTTPException(503, "Metadata unavailable") from error
    next_cursor = None
    if len(records) > limit:
        last = records[limit - 1]
        value = f"{last['created_at'].isoformat()}|{last['signal_id']}"
        next_cursor = base64.urlsafe_b64encode(value.encode()).decode()
    items = []
    for record in records[:limit]:
        record.pop("created_at")
        items.append(SignalSummary.model_validate(record))
    return Page(items=items, next_cursor=next_cursor, as_of=datetime.now(UTC))
