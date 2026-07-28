"""Global exception handlers for VoxSignal API."""

import traceback

import structlog
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from starlette.responses import Response

from vox_signal.core.config import settings
from vox_signal.core.errors import ErrorCodes
from vox_signal.core.middlewares import get_trace_id
from vox_signal.exceptions import VoxSignalException
from vox_signal.schema.response import ResponseUtils

logger: structlog.stdlib.BoundLogger = structlog.get_logger(__name__)


async def _handle_vox_signal_exception(request: Request, exc: Exception) -> Response:
	"""Handle VoxSignalException."""
	if not isinstance(exc, VoxSignalException):
		raise TypeError(f"Expected VoxSignalException, got {type(exc)}")

	trace_id = get_trace_id()

	logger.error(
		"VoxSignal exception",
		error_code=exc.code,
		user_message=exc.user_message,
		technical_message=exc.message,
		status_code=exc.status_code,
		context=exc.context,
		trace_id=trace_id,
		path=str(request.url.path),
		method=request.method,
	)

	return ResponseUtils.from_exception(exc, trace_id=trace_id)


async def _handle_validation_error(request: Request, exc: Exception) -> Response:
	"""Handle RequestValidationError."""
	if not isinstance(exc, RequestValidationError):
		raise TypeError(f"Expected RequestValidationError, got {type(exc)}")

	trace_id = get_trace_id()

	errors = exc.errors()
	error_details = [
		f"{' -> '.join(str(loc) for loc in e.get('loc', ()))}: {e.get('msg', 'Invalid value')}"
		for e in errors
	]

	user_message = (
		f"Validation error: {error_details[0]}"
		if len(error_details) == 1
		else f"Validation errors: {'; '.join(error_details)}"
	)

	logger.warning(
		"Validation error",
		errors=errors,
		trace_id=trace_id,
		path=str(request.url.path),
		method=request.method,
	)

	context: dict[str, object] | None = None
	if settings.app.DEBUG:
		context = {"errors": errors, "body": await _get_request_body_safe(request)}

	return ResponseUtils.error(
		message=user_message,
		code="VALIDATION_ERROR",
		suggested_actions=[
			"Check the request payload format",
			"Verify required fields are provided",
			"Ensure field values match expected types",
		],
		status_code=422,
		technical_details="Request validation failed",
		context=context,
		trace_id=trace_id,
	)


async def _handle_http_exception(request: Request, exc: Exception) -> Response:
	"""Handle HTTPException."""
	if not isinstance(exc, HTTPException):
		raise TypeError(f"Expected HTTPException, got {type(exc)}")

	trace_id = get_trace_id()

	status_to_code = {
		400: ErrorCodes.INT_UNEXPECTED_ERROR,
		401: ErrorCodes.INT_UNEXPECTED_ERROR,
		403: ErrorCodes.INT_UNEXPECTED_ERROR,
		404: ErrorCodes.INT_UNEXPECTED_ERROR,
		405: ErrorCodes.INT_UNEXPECTED_ERROR,
		408: ErrorCodes.CONN_TIMEOUT,
		429: ErrorCodes.SVC_RATE_LIMITED,
		500: ErrorCodes.INT_UNEXPECTED_ERROR,
		502: ErrorCodes.SVC_UNAVAILABLE,
		503: ErrorCodes.SVC_UNAVAILABLE,
		504: ErrorCodes.CONN_TIMEOUT,
	}

	error_code = status_to_code.get(exc.status_code, ErrorCodes.INT_UNEXPECTED_ERROR)

	log_level = "warning" if exc.status_code < 500 else "error"
	getattr(logger, log_level)(
		"HTTP exception",
		status_code=exc.status_code,
		detail=exc.detail,
		trace_id=trace_id,
		path=str(request.url.path),
		method=request.method,
	)

	message = str(exc.detail) if exc.detail else error_code.user_message

	return ResponseUtils.error(
		message=message,
		code=error_code.code,
		suggested_actions=list(error_code.suggested_actions),
		status_code=exc.status_code,
		technical_details=f"HTTP {exc.status_code}: {exc.detail}" if settings.app.DEBUG else None,
		trace_id=trace_id,
	)


async def _handle_generic_exception(request: Request, exc: Exception) -> Response:
	"""Handle unexpected exceptions."""
	trace_id = get_trace_id()

	logger.exception(
		"Unexpected exception",
		exception_type=type(exc).__name__,
		exception_message=str(exc),
		trace_id=trace_id,
		path=str(request.url.path),
		method=request.method,
	)

	technical_details: str | None = None
	context: dict[str, object] | None = None

	if settings.app.DEBUG:
		technical_details = f"{type(exc).__name__}: {exc!s}"
		context = {"traceback": traceback.format_exc()}

	error_code = ErrorCodes.INT_UNEXPECTED_ERROR

	return ResponseUtils.error(
		message=error_code.user_message,
		code=error_code.code,
		suggested_actions=list(error_code.suggested_actions),
		status_code=500,
		technical_details=technical_details,
		context=context,
		trace_id=trace_id,
	)


def register_exception_handlers(app: FastAPI) -> None:
	"""Register all exception handlers with the FastAPI application."""
	app.add_exception_handler(VoxSignalException, _handle_vox_signal_exception)
	app.add_exception_handler(RequestValidationError, _handle_validation_error)
	app.add_exception_handler(HTTPException, _handle_http_exception)
	app.add_exception_handler(Exception, _handle_generic_exception)

	logger.info("Exception handlers registered")


async def _get_request_body_safe(request: Request) -> str | None:
	"""Safely read request body for debugging."""
	try:
		body = await request.body()
		if len(body) > 1024:
			return f"<body truncated, {len(body)} bytes>"
		return body.decode("utf-8", errors="replace")
	except Exception:
		return None
