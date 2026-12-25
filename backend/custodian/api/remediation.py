"""Operator-native and session-imported recommendation interfaces."""

from typing import Annotated
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict

from custodian.api.judge import same_origin, session
from custodian.api.portable import owner_reports
from custodian.config import Settings, get_settings
from custodian.db.assessments import AssessmentStore
from custodian.db.metadata import InvestigationError, Metadata
from custodian.db.remediation import RecommendationStore
from custodian.remediation.assessment_contracts import Assessment
from custodian.remediation.context import load_imported_context, load_native_context
from custodian.remediation.contracts import Recommendation
from custodian.remediation.service import generate

router = APIRouter(tags=["remediation advice"])
SettingsDep = Annotated[Settings, Depends(get_settings)]


class GenerateRecommendation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    idempotency_key: UUID
    verification_id: UUID | None = None


def failure(error: Exception) -> HTTPException:
    code = str(error)
    if code.endswith("unavailable") or code == "unknown_investigation":
        return HTTPException(404, "Recommendation or source unavailable in this scope.")
    if code.endswith(("conflict", "busy", "required", "budget")):
        return HTTPException(409, "Recommendation admission unavailable.")
    return HTTPException(503, "Recommendation evidence or metadata unavailable.")


@router.post(
    "/api/v1/investigations/{investigation_id}/recommendations", response_model=Recommendation
)
async def native_generate(
    investigation_id: UUID,
    payload: GenerateRecommendation,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> Recommendation:
    same_origin(request)
    owner_reports(request, settings)
    response.headers["Cache-Control"] = "no-store"
    try:
        context = load_native_context(Metadata(settings), investigation_id, payload.verification_id)
        return await generate(settings, context, "operator", payload.idempotency_key)
    except (ValueError, psycopg.Error) as error:
        raise failure(error) from None


@router.get(
    "/api/v1/investigations/{investigation_id}/recommendations",
    response_model=list[Recommendation],
)
def native_list(
    investigation_id: UUID,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> list[Recommendation]:
    same_origin(request)
    owner_reports(request, settings)
    response.headers["Cache-Control"] = "no-store"
    try:
        return RecommendationStore(settings).list_for_investigation(investigation_id, "operator")
    except (InvestigationError, psycopg.Error) as error:
        raise failure(error) from None


@router.get(
    "/api/v1/investigations/{investigation_id}/recommendations/{recommendation_id}",
    response_model=Recommendation,
)
def native_get(
    investigation_id: UUID,
    recommendation_id: UUID,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> Recommendation:
    same_origin(request)
    owner_reports(request, settings)
    response.headers["Cache-Control"] = "no-store"
    try:
        return RecommendationStore(settings).get(recommendation_id, investigation_id, "operator")
    except (InvestigationError, psycopg.Error) as error:
        raise failure(error) from None


@router.post(
    "/api/v1/judge/investigations/{investigation_id}/recommendations", response_model=Recommendation
)
async def imported_generate(
    investigation_id: UUID,
    payload: GenerateRecommendation,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> Recommendation:
    identifier = session(request, settings)
    response.headers["Cache-Control"] = "no-store"
    if payload.verification_id is not None:
        raise HTTPException(422, "Imported sources use their immutable source result.")
    try:
        context = load_imported_context(Metadata(settings), investigation_id, identifier)
        return await generate(settings, context, str(identifier), payload.idempotency_key)
    except (ValueError, psycopg.Error) as error:
        raise failure(error) from None


@router.get(
    "/api/v1/judge/investigations/{investigation_id}/recommendations",
    response_model=list[Recommendation],
)
def imported_list(
    investigation_id: UUID,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> list[Recommendation]:
    identifier = session(request, settings)
    response.headers["Cache-Control"] = "no-store"
    try:
        return RecommendationStore(settings).list_for_investigation(
            investigation_id, str(identifier)
        )
    except (InvestigationError, psycopg.Error) as error:
        raise failure(error) from None


@router.get(
    "/api/v1/judge/investigations/{investigation_id}/recommendations/{recommendation_id}",
    response_model=Recommendation,
)
def imported_get(
    investigation_id: UUID,
    recommendation_id: UUID,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> Recommendation:
    identifier = session(request, settings)
    response.headers["Cache-Control"] = "no-store"
    try:
        return RecommendationStore(settings).get(
            recommendation_id, investigation_id, str(identifier)
        )
    except (InvestigationError, psycopg.Error) as error:
        raise failure(error) from None


@router.post(
    "/api/v1/investigations/{investigation_id}/recommendations/{recommendation_id}/assessments",
    response_model=Assessment,
)
def native_assess(
    investigation_id: UUID,
    recommendation_id: UUID,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> Assessment:
    same_origin(request)
    owner_reports(request, settings)
    response.headers["Cache-Control"] = "no-store"
    try:
        return AssessmentStore(settings).generate(recommendation_id, investigation_id, "operator")
    except (ValueError, psycopg.Error) as error:
        raise failure(error) from None


@router.get(
    "/api/v1/investigations/{investigation_id}/recommendations/{recommendation_id}/assessments",
    response_model=list[Assessment],
)
def native_assessment_list(
    investigation_id: UUID,
    recommendation_id: UUID,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> list[Assessment]:
    same_origin(request)
    owner_reports(request, settings)
    response.headers["Cache-Control"] = "no-store"
    try:
        return AssessmentStore(settings).list_for_recommendation(
            recommendation_id, investigation_id, "operator"
        )
    except (ValueError, psycopg.Error) as error:
        raise failure(error) from None


@router.get(
    "/api/v1/investigations/{investigation_id}/recommendations/{recommendation_id}/assessments/{assessment_id}",
    response_model=Assessment,
)
def native_assessment_get(
    investigation_id: UUID,
    recommendation_id: UUID,
    assessment_id: UUID,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> Assessment:
    same_origin(request)
    owner_reports(request, settings)
    response.headers["Cache-Control"] = "no-store"
    try:
        return AssessmentStore(settings).get(
            assessment_id, recommendation_id, investigation_id, "operator"
        )
    except (ValueError, psycopg.Error) as error:
        raise failure(error) from None


@router.post(
    "/api/v1/judge/investigations/{investigation_id}/recommendations/{recommendation_id}/assessments",
    response_model=Assessment,
)
def imported_assess(
    investigation_id: UUID,
    recommendation_id: UUID,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> Assessment:
    identifier = session(request, settings)
    response.headers["Cache-Control"] = "no-store"
    try:
        return AssessmentStore(settings).generate(
            recommendation_id, investigation_id, str(identifier)
        )
    except (ValueError, psycopg.Error) as error:
        raise failure(error) from None


@router.get(
    "/api/v1/judge/investigations/{investigation_id}/recommendations/{recommendation_id}/assessments",
    response_model=list[Assessment],
)
def imported_assessment_list(
    investigation_id: UUID,
    recommendation_id: UUID,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> list[Assessment]:
    identifier = session(request, settings)
    response.headers["Cache-Control"] = "no-store"
    try:
        return AssessmentStore(settings).list_for_recommendation(
            recommendation_id, investigation_id, str(identifier)
        )
    except (ValueError, psycopg.Error) as error:
        raise failure(error) from None


@router.get(
    "/api/v1/judge/investigations/{investigation_id}/recommendations/{recommendation_id}/assessments/{assessment_id}",
    response_model=Assessment,
)
def imported_assessment_get(
    investigation_id: UUID,
    recommendation_id: UUID,
    assessment_id: UUID,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> Assessment:
    identifier = session(request, settings)
    response.headers["Cache-Control"] = "no-store"
    try:
        return AssessmentStore(settings).get(
            assessment_id, recommendation_id, investigation_id, str(identifier)
        )
    except (ValueError, psycopg.Error) as error:
        raise failure(error) from None
