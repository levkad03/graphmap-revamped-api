"""All API errors use the same body as the core: { "error": code, "message": text }."""

from typing import Any

from advanced_alchemy.exceptions import (
    DuplicateKeyError,
    ForeignKeyError,
    IntegrityError,
    NotFoundError,
    RepositoryError,
)
from litestar import Request, Response
from litestar.exceptions import HTTPException, ValidationException
from litestar.status_codes import (
    HTTP_404_NOT_FOUND,
    HTTP_409_CONFLICT,
    HTTP_500_INTERNAL_SERVER_ERROR,
)

CODES = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
}


def error_response(code: str, message: str, status_code: int) -> Response[dict[str, str]]:
    return Response({"error": code, "message": message}, status_code=status_code)


def validation_message(exc: ValidationException) -> str:
    # extra is a list of { message, key, source } from msgspec validation
    if isinstance(exc.extra, list) and exc.extra:
        return "; ".join(f"{e.get('key', '')}: {e.get('message', '')}" for e in exc.extra)
    return exc.detail


def http_exception_handler(_: Request[Any, Any, Any], exc: HTTPException) -> Response[Any]:
    if isinstance(exc, ValidationException):
        return error_response("validation_error", validation_message(exc), exc.status_code)
    code = CODES.get(exc.status_code, "http_error")
    return error_response(code, exc.detail, exc.status_code)


def repository_exception_handler(
    request: Request[Any, Any, Any], exc: RepositoryError
) -> Response[Any]:
    if isinstance(exc, NotFoundError):
        return error_response("not_found", "Resource not found", HTTP_404_NOT_FOUND)
    if isinstance(exc, (DuplicateKeyError, IntegrityError, ForeignKeyError)):
        return error_response("conflict", "Conflicts with existing data", HTTP_409_CONFLICT)
    return internal_error_handler(request, exc)


def internal_error_handler(request: Request[Any, Any, Any], exc: Exception) -> Response[Any]:
    # Log the real error, but never send internals to the client
    request.logger.exception("Unhandled error", exc_info=exc)
    return error_response("internal_error", "Something went wrong", HTTP_500_INTERNAL_SERVER_ERROR)


exception_handlers = {
    HTTPException: http_exception_handler,
    RepositoryError: repository_exception_handler,
    Exception: internal_error_handler,
}
