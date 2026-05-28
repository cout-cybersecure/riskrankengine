"""Domain error types and FastAPI exception handlers.

Routes raise these semantic errors; the handlers registered in ``app.main``
translate them into consistent JSON responses. This keeps HTTP concerns out of
the service and repository layers.
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class RiskRankError(Exception):
    """Base class for all application errors."""

    status_code: int = 500
    code: str = "internal_error"

    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFoundError(RiskRankError):
    status_code = 404
    code = "not_found"


class ValidationFailedError(RiskRankError):
    status_code = 422
    code = "validation_failed"


class IngestError(RiskRankError):
    status_code = 400
    code = "ingest_error"


class UnsupportedAdapterError(IngestError):
    code = "unsupported_adapter"


def _error_payload(code: str, message: str, details: dict[str, Any]) -> dict[str, Any]:
    return {"error": {"code": code, "message": message, "details": details}}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(RiskRankError)
    async def _handle_riskrank_error(_: Request, exc: RiskRankError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(exc.code, exc.message, exc.details),
        )
