"""Domain errors and their HTTP form: {"error", "message", "detail"}."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class StudioError(Exception):
    status = 400
    code = "bad_request"

    def __init__(self, message: str, **detail):
        super().__init__(message)
        self.message = message
        self.detail = detail


class NotFound(StudioError):
    status = 404
    code = "not_found"


class ConflictingVersion(StudioError):
    status = 409
    code = "conflicting_version"


class UnsupportedAudio(StudioError):
    status = 400
    code = "unsupported_audio"


class UploadTooLarge(StudioError):
    status = 413
    code = "upload_too_large"


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(StudioError)
    async def _handle(_request: Request, exc: StudioError):
        return JSONResponse(
            status_code=exc.status,
            content={"error": exc.code, "message": exc.message, "detail": exc.detail},
        )
