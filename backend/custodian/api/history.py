"""Bounded past-case retrieval. Similarity is coarse domain overlap only."""

from __future__ import annotations

from typing import Annotated, Any

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query

from custodian.config import Settings, get_settings
from custodian.db.metadata import InvestigationError, Metadata
from custodian.evidence.ledger import digest

router = APIRouter(prefix="/api/v1", tags=["history"])


@router.get("/past-incidents")
def history(
    settings: Annotated[Settings, Depends(get_settings)],
    domain: Annotated[str, Query(pattern=r"^[a-z_]{1,32}$")],
) -> dict[str, Any]:
    try:
        with Metadata(settings).connect() as conn:
            conn.read_only = True
            rows = conn.execute(
                """SELECT * FROM (SELECT DISTINCT ON (investigation_id)
                investigation_id,verification_id,result,result_sha256,created_at
                FROM app.verification_results
                ORDER BY investigation_id,created_at DESC,verification_id) latest
                WHERE result->'report'->>'domain'=%s
                AND result->'report'->>'outcome'='diagnosed'
                ORDER BY created_at DESC,verification_id LIMIT 5""",
                (domain,),
            ).fetchall()
        if any(digest(r["result"]) != r["result_sha256"] for r in rows):
            raise ValueError("history_integrity")
    except (psycopg.Error, InvestigationError, ValueError) as error:
        raise HTTPException(503, "Past evidence unavailable") from error
    return {
        "items": [
            {
                "investigation_id": r["investigation_id"],
                "verification_id": r["verification_id"],
                "report": r["result"]["report"],
            }
            for r in rows
        ],
        "similarity": "exact_domain_only",
        "limitations": [
            "Historical evidence is context and never verifies a current claim.",
            "Domain overlap is coarse. Relevant and contradictory cases may be absent.",
            "No match by incident ID, error string, table name or expected answer.",
        ],
    }
