"""
API response utilities for VoxSignal.

This module provides:
- APIResponse: JSON response class with standard structure
- ResponseUtils: Factory methods for creating responses
"""

from typing import Any

from starlette.responses import JSONResponse

from vox_signal.core.config import settings
from vox_signal.core.constants import StatusEnum
from vox_signal.core.errors import ErrorCode, ErrorCodes
from vox_signal.exceptions import VoxSignalException
from vox_signal.schema.base import BaseResponseSchema, ErrorDebugInfo, ErrorDetail


class APIResponse(JSONResponse):
	"""
	Standard JSON response for VoxSignal API.

	This class ensures all API responses follow the same structure:
	- status: 'success', 'failure', or 'pending'
	- message: Human-readable message
	- data: Response payload (optional)
	- error: Error details (optional, only on failure)

	Usage:
		# Success response
		return APIResponse(
			status=StatusEnum.SUCCESS,
			message="Agent retrieved successfully",
			data={"id": "agent:123"}
		)

		# Error response
		return APIResponse(
			status=StatusEnum.FAILURE,
			message="Agent not found",
			error=ErrorDetail(code="AGENT_NOT_FOUND", suggested_actions=[...]),
			status_code=404
		)

	"""

	def __init__(
		self,
		status: StatusEnum,
		message: str,
		data: Any | None = None,
		error: ErrorDetail | None = None,
		status_code: int = 200,
		headers: dict[str, Any] | None = None,
	) -> None:
		content = BaseResponseSchema(
			status=status,
			message=message,
			data=data,
			error=error,
		).model_dump(exclude_none=True, by_alias=True)

		super().__init__(content=content, status_code=status_code, headers=headers)


class ResponseUtils:
	"""
	Factory methods for creating standard API responses.

	This class provides convenient methods for creating success and error
	responses with consistent structure.

	Usage:
		# Simple success
		return ResponseUtils.success("Operation completed")

		# Success with data
		return ResponseUtils.success(
			"Agent retrieved",
			data={"id": "agent:123"}
		)

		# Error from exception
		try:
			...
		except VoxSignalException as e:
			return ResponseUtils.from_exception(e)

		# Error from code
		return ResponseUtils.error_from_code(
			ErrorCodes.AGENT_NOT_FOUND,
			context={"agent_id": "agent:123"}
		)

	"""

	@staticmethod
	def success(
		message: str,
		data: dict[str, Any] | list[dict[str, Any]] | None = None,
		status_code: int = 200,
	) -> APIResponse:
		"""
		Create a success response.

		Args:
			message: Human-readable success message
			data: Optional response payload
			status_code: HTTP status code (default 200)

		Returns:
			APIResponse with status='success'

		"""
		return APIResponse(
			status=StatusEnum.SUCCESS,
			message=message,
			data=data,
			status_code=status_code,
		)

	@staticmethod
	def pending(
		message: str,
		data: dict[str, Any] | None = None,
		status_code: int = 202,
	) -> APIResponse:
		"""
		Create a pending response for async operations.

		Args:
			message: Human-readable status message
			data: Optional response payload (e.g., task ID)
			status_code: HTTP status code (default 202 Accepted)

		Returns:
			APIResponse with status='pending'

		"""
		return APIResponse(
			status=StatusEnum.PENDING,
			message=message,
			data=data,
			status_code=status_code,
		)

	@staticmethod
	def error(
		message: str,
		code: str = "INT_UNEXPECTED_ERROR",
		suggested_actions: list[str] | None = None,
		status_code: int = 500,
		technical_details: str | None = None,
		context: dict[str, Any] | None = None,
		trace_id: str | None = None,
	) -> APIResponse:
		"""
		Create an error response with full control over all fields.

		Args:
			message: User-friendly error message
			code: Error code string
			suggested_actions: Actions user can take
			status_code: HTTP status code
			technical_details: Technical message (debug only)
			context: Additional context (debug only)
			trace_id: Request trace ID (debug only)

		Returns:
			APIResponse with status='failure' and error details

		"""
		# Only include debug info in development mode
		debug: ErrorDebugInfo | None = None
		if settings.app.DEBUG and (technical_details or context or trace_id):
			debug = ErrorDebugInfo(
				technical_details=technical_details,
				context=context,
				trace_id=trace_id,
			)

		error_detail = ErrorDetail(
			code=code,
			suggested_actions=suggested_actions or [],
			debug=debug,
		)

		return APIResponse(
			status=StatusEnum.FAILURE,
			message=message,
			error=error_detail,
			status_code=status_code,
		)

	@staticmethod
	def error_from_code(
		error_code: ErrorCode,
		message: str | None = None,
		technical_details: str | None = None,
		context: dict[str, Any] | None = None,
		trace_id: str | None = None,
	) -> APIResponse:
		"""
		Create an error response from an ErrorCode.

		Args:
			error_code: ErrorCode from ErrorCodes registry
			message: Optional override for user message
			technical_details: Technical message (debug only)
			context: Additional context (debug only)
			trace_id: Request trace ID (debug only)

		Returns:
			APIResponse with status='failure' and error details

		"""
		return ResponseUtils.error(
			message=message or error_code.user_message,
			code=error_code.code,
			suggested_actions=list(error_code.suggested_actions),
			status_code=error_code.status_code,
			technical_details=technical_details,
			context=context,
			trace_id=trace_id,
		)

	@staticmethod
	def from_exception(
		exception: VoxSignalException,
		trace_id: str | None = None,
	) -> APIResponse:
		"""
		Create an error response from a VoxSignalException.

		This method automatically extracts all error information from
		the exception and creates an appropriate API response.

		Args:
			exception: The VoxSignalException to convert
			trace_id: Optional trace ID for debugging

		Returns:
			APIResponse with status='failure' and error details

		"""
		return ResponseUtils.error(
			message=exception.user_message,
			code=exception.code,
			suggested_actions=list(exception.suggested_actions),
			status_code=exception.status_code,
			technical_details=exception.message,
			context=exception.context,
			trace_id=trace_id,
		)

	@staticmethod
	def from_exception_code(
		code: str,
		message: str | None = None,
		context: dict[str, Any] | None = None,
		trace_id: str | None = None,
	) -> APIResponse:
		"""
		Create an error response by looking up an error code string.

		Args:
			code: Error code string (e.g., 'AGENT_NOT_FOUND')
			message: Optional override for user message
			context: Additional context (debug only)
			trace_id: Request trace ID (debug only)

		Returns:
			APIResponse with status='failure' and error details

		"""
		error_code = ErrorCodes.get_or_default(code)
		return ResponseUtils.error_from_code(
			error_code=error_code,
			message=message,
			technical_details=None,
			context=context,
			trace_id=trace_id,
		)

	# =========================================================================
	# Legacy methods for backwards compatibility
	# =========================================================================

	@staticmethod
	def create_success_response(
		message: str,
		data: dict[str, Any] | list[dict[str, Any]] | None = None,
	) -> APIResponse:
		"""
		Legacy method for creating success responses.

		Deprecated: Use ResponseUtils.success() instead.
		"""
		return ResponseUtils.success(message=message, data=data)

	@staticmethod
	def create_error_response(
		status_code: int,
		message: str,
	) -> APIResponse:
		"""
		Legacy method for creating error responses.

		Deprecated: Use ResponseUtils.error() or ResponseUtils.from_exception() instead.
		"""
		return ResponseUtils.error(
			message=message,
			status_code=status_code,
		)
