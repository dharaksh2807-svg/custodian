"""Structured error responses and safe exception handling."""

from __future__ import annotations

import logging
from typing import Any
from uuid import UUID, uuid4

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException as StarletteHTTPException

from custodian.logging_utils import correlation_id_var, redact_text

logger = logging.getLogger(__name__)


class ErrorDetail(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str | None = None


class ErrorBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    request_id: UUID
    retryable: bool
    details: ErrorDetail | None = None


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    error: ErrorBody


def _current_request_id() -> UUID:
    raw = correlation_id_var.get()
    try:
        return UUID(raw)
    except ValueError:
        return uuid4()


def build_error_response(
    *,
    status_code: int,
    code: str,
    message: str,
    retryable: bool = False,
    field: str | None = None,
) -> JSONResponse:
    """Create a canonical ErrorResponse JSONResponse."""
    body = ErrorResponse(
        error=ErrorBody(
            code=code,
            message=redact_text(message),
            request_id=_current_request_id(),
            retryable=retryable,
            details=ErrorDetail(field=field) if field is not None else None,
        )
    )
    return JSONResponse(status_code=status_code, content=body.model_dump(mode="json"))


def register_exception_handlers(app: FastAPI) -> None:
    """Register safe, structured exception handlers on the FastAPI app."""

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        _request: Request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        code_map: dict[int, str] = {
            400: "bad_request",
            401: "unauthorized",
            403: "forbidden",
            404: "not_found",
            409: "conflict",
            422: "validation_error",
            429: "rate_limited",
            501: "not_implemented",
            503: "service_unavailable",
            504: "gateway_timeout",
        }
        code = code_map.get(exc.status_code, "http_error")
        message = exc.detail if isinstance(exc.detail, str) else "Request failed"
        retryable = exc.status_code in {429, 503, 504}
        return build_error_response(
            status_code=exc.status_code,
            code=code,
            message=message,
            retryable=retryable,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        first_field: str | None = None
        errors: list[Any] = list(exc.errors())
        if errors and isinstance(errors[0], dict):
            loc = errors[0].get("loc", ())
            if loc:
                first_field = ".".join(str(part) for part in loc)
        return build_error_response(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            code="validation_error",
            message="Request payload or query parameters failed schema validation",
            retryable=False,
            field=first_field,
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.error("Unhandled exception: %s", type(exc).__name__, exc_info=True)
        return build_error_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="An unexpected internal error occurred",
            retryable=False,
        )
