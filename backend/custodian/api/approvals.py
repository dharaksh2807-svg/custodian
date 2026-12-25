"""Shared native/operator and imported/session review interfaces. Advice is inert."""

from typing import Annotated, Any
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import PlainTextResponse

from custodian.api.judge import same_origin, session
from custodian.api.portable import owner_reports
from custodian.config import Settings, get_settings
from custodian.db.approvals import ApprovalStore
from custodian.evidence.ledger import digest
from custodian.remediation.approval import readable
from custodian.remediation.approval_contracts import (
    ApprovalExport,
    ApprovalPackage,
    CreatePackage,
    HumanDecision,
    PackageVersion,
    ReviewActor,
    ReviewState,
    SubmitDecision,
)

router = APIRouter(tags=["engineering review"])
SettingsDep = Annotated[Settings, Depends(get_settings)]
NATIVE = "/api/v1/investigations/{investigation_id}/approval-packages"
IMPORTED = "/api/v1/judge/investigations/{investigation_id}/approval-packages"


def principal(request: Request, settings: Settings) -> str:
    same_origin(request)
    if request.url.path.startswith("/api/v1/judge/"):
        return str(session(request, settings))
    owner_reports(request, settings)
    return "operator"


def authenticated_actor(request: Request, settings: Settings, subject: str) -> ReviewActor:
    if subject == "operator":
        # Historical read APIs allow local capability-free access. Human decision
        # attribution requires the existing credential even in local/test mode.
        if (
            settings.operator_token is None
            or not settings.operator_token.get_secret_value().strip()
        ):
            raise HTTPException(
                403, "Configure and present the operator credential to record a decision."
            )
        owner_reports(request, settings)
    return ReviewActor(
        kind="shared_operator" if subject == "operator" else "judge_session",
        subject=subject,
        authentication="operator_token" if subject == "operator" else "judge_session_cookie",
        qualification="authenticated_test" if settings.app_env == "test" else "runtime",
    )


CONFLICT_MESSAGES: dict[str, str] = {
    "decision_package_conflict": (
        "Package is stale or digest does not match the current revision. Reload before deciding."
    ),
    "decision_head_conflict": (
        "Another decision was already recorded against the previous head. "
        "Reload decision history before resubmitting."
    ),
    "decision_reconsideration_required": (
        "Provide a reconsideration reason when recording a subsequent decision."
    ),
    "decision_conditions_required": (
        "Acknowledge every published review condition before endorsing."
    ),
    "decision_endorsement_conflict": (
        "This package is not eligible for remediation endorsement."
    ),
    "decision_questions_required": (
        "Select at least one unresolved question or add a reviewer question when "
        "requesting further investigation."
    ),
    "decision_idempotency_conflict": (
        "This idempotency key was already used with a different decision payload."
    ),
    "decision_rationale_required": "Provide a non-empty rationale and valid follow-up questions.",
    "package_version_conflict": (
        "A newer approval package revision already exists. Reload package versions."
    ),
    "package_source_version_conflict": (
        "Cannot create a package from an older assessment after a newer revision exists."
    ),
}


def failure(error: Exception) -> HTTPException:
    code = str(error)
    if code.endswith("unavailable") or code == "unknown_investigation":
        return HTTPException(404, "Package or source unavailable in this scope.")
    if code in CONFLICT_MESSAGES:
        return HTTPException(409, CONFLICT_MESSAGES[code])
    if code.endswith(("conflict", "required")):
        return HTTPException(
            409, "Review conflict. Reload the package, review head and required conditions."
        )
    return HTTPException(503, "Review evidence or metadata unavailable.")


@router.post(NATIVE, response_model=ApprovalPackage)
@router.post(IMPORTED, response_model=ApprovalPackage)
def create_package(
    investigation_id: UUID,
    payload: CreatePackage,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> ApprovalPackage:
    subject = principal(request, settings)
    response.headers["Cache-Control"] = "no-store"
    try:
        package = ApprovalStore(settings).create(payload, investigation_id, subject)
        response.headers["X-Package-SHA256"] = digest(package.model_dump(mode="json"))
        return package
    except (ValueError, psycopg.Error) as error:
        raise failure(error) from None


@router.get(NATIVE, response_model=list[PackageVersion])
@router.get(IMPORTED, response_model=list[PackageVersion])
def versions(
    investigation_id: UUID,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> list[PackageVersion]:
    subject = principal(request, settings)
    response.headers["Cache-Control"] = "no-store"
    try:
        return ApprovalStore(settings).versions(investigation_id, subject)
    except (ValueError, psycopg.Error) as error:
        raise failure(error) from None


@router.get(NATIVE + "/{package_id}", response_model=ApprovalPackage)
@router.get(IMPORTED + "/{package_id}", response_model=ApprovalPackage)
def get_package(
    investigation_id: UUID,
    package_id: UUID,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> ApprovalPackage:
    subject = principal(request, settings)
    response.headers["Cache-Control"] = "no-store"
    try:
        package = ApprovalStore(settings).get(package_id, investigation_id, subject)
        response.headers["X-Package-SHA256"] = digest(package.model_dump(mode="json"))
        return package
    except (ValueError, psycopg.Error) as error:
        raise failure(error) from None


def exported(
    investigation_id: UUID,
    package_id: UUID,
    request: Request,
    settings: Settings,
) -> dict[str, Any]:
    subject = principal(request, settings)
    try:
        return ApprovalStore(settings).export(package_id, investigation_id, subject)
    except (ValueError, psycopg.Error) as error:
        raise failure(error) from None


@router.get(NATIVE + "/{package_id}/review", response_model=ReviewState)
@router.get(IMPORTED + "/{package_id}/review", response_model=ReviewState)
def review(
    investigation_id: UUID,
    package_id: UUID,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> ReviewState:
    response.headers["Cache-Control"] = "no-store"
    return ReviewState.model_validate(
        exported(investigation_id, package_id, request, settings)["review"]
    )


@router.get(NATIVE + "/{package_id}/decisions", response_model=list[HumanDecision])
@router.get(IMPORTED + "/{package_id}/decisions", response_model=list[HumanDecision])
def history(
    investigation_id: UUID,
    package_id: UUID,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> list[HumanDecision]:
    response.headers["Cache-Control"] = "no-store"
    value = exported(investigation_id, package_id, request, settings)
    return [HumanDecision.model_validate(item) for item in value["decisions"]]


@router.post(NATIVE + "/{package_id}/decisions", response_model=HumanDecision)
@router.post(IMPORTED + "/{package_id}/decisions", response_model=HumanDecision)
def decide(
    investigation_id: UUID,
    package_id: UUID,
    payload: SubmitDecision,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> HumanDecision:
    subject = principal(request, settings)
    actor = authenticated_actor(request, settings, subject)
    response.headers["Cache-Control"] = "no-store"
    try:
        return ApprovalStore(settings).decide(package_id, investigation_id, subject, actor, payload)
    except (ValueError, psycopg.Error) as error:
        raise failure(error) from None


@router.get(NATIVE + "/{package_id}/export.json", response_model=ApprovalExport)
@router.get(IMPORTED + "/{package_id}/export.json", response_model=ApprovalExport)
def json_export(
    investigation_id: UUID,
    package_id: UUID,
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> ApprovalExport:
    value = exported(investigation_id, package_id, request, settings)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Package-SHA256"] = value["package_sha256"]
    response.headers["Content-Disposition"] = (
        f'attachment; filename="custodian-package-{package_id}.json"'
    )
    return ApprovalExport.model_validate(value)


@router.get(NATIVE + "/{package_id}/export.md", response_class=PlainTextResponse)
@router.get(IMPORTED + "/{package_id}/export.md", response_class=PlainTextResponse)
def markdown_export(
    investigation_id: UUID,
    package_id: UUID,
    request: Request,
    settings: SettingsDep,
) -> PlainTextResponse:
    value = exported(investigation_id, package_id, request, settings)
    return PlainTextResponse(
        readable(value),
        media_type="text/markdown",
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "X-Package-SHA256": value["package_sha256"],
            "Content-Disposition": f'attachment; filename="custodian-package-{package_id}.md"',
        },
    )
