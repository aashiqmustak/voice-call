"""
Centralized exception module for VoxSignal application.

This module provides a comprehensive exception hierarchy for the application,
with support for:
- Error codes (for programmatic error handling)
- User-friendly messages (safe for end users)
- Technical messages (for logging)
- Suggested actions (for error resolution)
- Context data (for debugging)

Exception Hierarchy:
	VoxSignalException (base)
	|── ConfigException           → Configuration errors (CFG_*)
	|── SecurityException         → Security errors (SEC_*)
	|── ServiceException          → External service errors
	|   |── AgentServiceException    → Agent fetch/config errors (AGENT_*)
	|   |── CallServiceException     → Call lifecycle errors (CALL_*)
	|   |── UploadServiceException   → Recording/transcript uploads (REC_*, TRANS_*)
	|── ConnectionException       → Transport errors
	|   |── WebRTCConnectionException   → WebRTC errors (CONN_WEBRTC_*)
	|   |── WebSocketConnectionException → WebSocket errors (CONN_WEBSOCKET_*)
	|   |── TwilioConnectionException   → Twilio errors (CONN_TWILIO_*)
	|── TaskException             → Processing/task errors (TASK_*)

Usage:
	from vox_signal.exceptions import (
		VoxSignalException,
		AgentServiceException,
		CallServiceException,
	)
	from vox_signal.core.errors import ErrorCodes

	# Using factory methods (recommended)
	raise AgentServiceException.not_found("agent:123")

	# Using constructor directly
	raise CallServiceException(
		message="Failed to create call: 503 from data-vault",
		error_code=ErrorCodes.CALL_CREATION_FAILED,
		call_sid="CA123456"
	)

"""

from typing import Any, override

from vox_signal.core.errors.codes import ErrorCode, ErrorCodes
from vox_signal.exceptions.base import (
	ConfigException,
	SecurityException,
	VoxSignalException,
)
from vox_signal.exceptions.connection import (
	ConnectionException,
	TwilioConnectionException,
	WebRTCConnectionException,
	WebSocketConnectionException,
)
from vox_signal.exceptions.service import (
	AgentServiceException,
	CallServiceException,
	ServiceException,
	UploadServiceException,
)


class TaskException(VoxSignalException):
	"""
	Exception raised when there's an error in task execution.

	This exception is used for errors related to processing tasks,
	input validation, or execution failures within the Pipecat pipeline.

	Args:
		message: Technical error message for logging
		error_code: ErrorCode instance (defaults to INT_PIPELINE_ERROR)
		error_type: Legacy error type string (for backwards compatibility)
		context: Additional context for debugging
		status_code: HTTP status code (defaults to 422)

	Example:
		>>> raise TaskException(
		...     message="Pipeline execution failed: LLM timeout",
		...     error_type="llm_timeout",
		...     context={"call_sid": "CA123456"},
		... )

	"""

	def __init__(
		self,
		message: str,
		error_code: ErrorCode | None = None,
		error_type: str = "execution_error",
		context: dict[str, Any] | None = None,
		status_code: int = 422,
	) -> None:
		self._error_type: str = error_type
		super().__init__(
			message=message,
			error_code=error_code or ErrorCodes.INT_PIPELINE_ERROR,
			context={**(context or {}), "error_type": error_type},
			status_code=status_code,
		)

	@property
	def error_type(self) -> str:
		"""Legacy error type string for backwards compatibility."""
		return self._error_type

	@property
	def codename(self) -> str:
		"""
		Legacy codename property for backwards compatibility.

		Returns format: 'TaskException::error_type'
		"""
		return f"{self.__class__.__name__}::{self._error_type}"

	@override
	def to_dict(self, include_debug: bool = False) -> dict[str, str]:
		"""
		Convert exception to a dictionary for API responses.

		This extends the base implementation to include legacy fields
		for backwards compatibility.

		Args:
			include_debug: If True, include technical details

		Returns:
			Dictionary representation suitable for JSON serialization

		"""
		result = super().to_dict(include_debug=include_debug)
		# Add legacy field for backwards compatibility
		result["type"] = self.codename
		return result


__all__ = [
	"AgentServiceException",
	"CallServiceException",
	"ConfigException",
	# Connection exceptions
	"ConnectionException",
	"SecurityException",
	# Service exceptions
	"ServiceException",
	# Task exceptions
	"TaskException",
	"TwilioConnectionException",
	"UploadServiceException",
	# Base exceptions
	"VoxSignalException",
	"WebRTCConnectionException",
	"WebSocketConnectionException",
]
