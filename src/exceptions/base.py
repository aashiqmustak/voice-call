"""
Base exception classes for VoxSignal.

This module defines the exception hierarchy used throughout the application.
All exceptions include:
- Error code for consistent error identification
- User-friendly messages for API responses
- Technical messages for logging
- Optional context for debugging

Exception Hierarchy:
	VoxSignalException (base)
	├── ConfigException       → Configuration errors (CFG_*)
	├── SecurityException     → Security errors (SEC_*)
	├── ServiceException      → External service errors (SVC_*, AGENT_*, CALL_*, REC_*, TRANS_*)
	├── ConnectionException   → Transport/connection errors (CONN_*)
	└── TaskException         → Processing/task errors (TASK_*)
"""

from typing import Any, override

from vox_signal.core.errors.codes import ErrorCode, ErrorCodes


class VoxSignalException(Exception):
	"""
	Base exception for all VoxSignal errors.

	This exception provides a consistent interface for error handling across
	the application, including support for:
	- Error codes (for programmatic error handling)
	- User-friendly messages (safe for end users)
	- Technical messages (for logging)
	- Context data (for debugging)
	- HTTP status codes (for API responses)

	Args:
		message: Technical error message for logging (internal use)
		error_code: ErrorCode instance from ErrorCodes registry
		user_message: Optional override for the user-facing message
		context: Optional dictionary with additional context for debugging
		status_code: Optional override for HTTP status code

	Example:
		>>> from vox_signal.core.errors import ErrorCodes
		>>> raise VoxSignalException(
		...     message="Failed to fetch agent: connection refused",
		...     error_code=ErrorCodes.AGENT_FETCH_FAILED,
		...     context={"agent_id": "agent:123", "retry_count": 3},
		... )

	"""

	def __init__(
		self,
		message: str,
		error_code: ErrorCode | None = None,
		user_message: str | None = None,
		context: dict[str, Any] | None = None,
		status_code: int | None = None,
	) -> None:
		super().__init__(message)

		# Use provided error code or default to unexpected error
		self._error_code: ErrorCode = error_code or ErrorCodes.INT_UNEXPECTED_ERROR

		# Technical message for logs
		self._message: str = message

		# User-friendly message (from error code if not overridden)
		self._user_message: str = user_message or self._error_code.user_message

		# Additional context for debugging
		self._context: dict[str, Any] = context or {}

		# HTTP status code (from error code if not overridden)
		self._status_code: int = status_code or self._error_code.status_code

	@property
	def code(self) -> str:
		"""The error code string (e.g., 'AGENT_NOT_FOUND')."""
		return self._error_code.code

	@property
	def error_code(self) -> ErrorCode:
		"""The full ErrorCode instance."""
		return self._error_code

	@property
	def message(self) -> str:
		"""Technical error message for logging."""
		return self._message

	@property
	def user_message(self) -> str:
		"""User-friendly error message safe for API responses."""
		return self._user_message

	@property
	def context(self) -> dict[str, Any]:
		"""Additional context for debugging."""
		return self._context

	@property
	def status_code(self) -> int:
		"""HTTP status code for API responses."""
		return self._status_code

	@property
	def suggested_actions(self) -> tuple[str, ...]:
		"""Suggested actions for the user to resolve the error."""
		return self._error_code.suggested_actions

	@override
	def __str__(self) -> str:
		return self._message

	def to_dict(self, include_debug: bool = False) -> dict[str, Any]:
		"""
		Convert exception to a dictionary for API responses.

		Args:
			include_debug: If True, include technical details (for development only)

		Returns:
			Dictionary representation suitable for JSON serialization

		"""
		result: dict[str, Any] = {
			"code": self.code,
			"message": self.user_message,
			"suggestedActions": list(self.suggested_actions),
		}

		if include_debug:
			result["debug"] = {
				"technicalDetails": self._message,
				"context": self._context,
			}

		return result

	@classmethod
	def from_code(
		cls,
		error_code: ErrorCode,
		message: str | None = None,
		context: dict[str, Any] | None = None,
	) -> "VoxSignalException":
		"""
		Create an exception from an error code.

		Args:
			error_code: The error code to use
			message: Optional technical message (defaults to user_message)
			context: Optional context for debugging

		Returns:
			A new VoxSignalException instance

		"""
		return cls(
			message=message or error_code.user_message,
			error_code=error_code,
			context=context,
		)


class ConfigException(VoxSignalException):
	"""
	Exception raised for configuration errors.

	Used for:
	- Missing required configuration values
	- Invalid configuration values
	- Environment variable issues

	Example:
		>>> raise ConfigException(
		...     message="DATA_VAULT_BASE_URL not set in environment",
		...     error_code=ErrorCodes.CFG_DATA_VAULT_URL_MISSING,
		... )

	"""

	def __init__(
		self,
		message: str,
		error_code: ErrorCode | None = None,
		context: dict[str, Any] | None = None,
		status_code: int = 500,
	) -> None:
		super().__init__(
			message=message,
			error_code=error_code or ErrorCodes.CFG_MISSING_REQUIRED,
			context=context,
			status_code=status_code,
		)


class SecurityException(VoxSignalException):
	"""
	Exception raised for security-related errors.

	Used for:
	- SSL/TLS configuration issues
	- Certificate validation failures
	- Authentication failures
	- Authorization failures

	Example:
		>>> raise SecurityException(
		...     message="SSL certificate verification failed", context={"hostname": "api.example.com"}
		... )

	"""

	def __init__(
		self,
		message: str,
		error_code: ErrorCode | None = None,
		context: dict[str, Any] | None = None,
		status_code: int = 500,
	) -> None:
		super().__init__(
			message=message,
			error_code=error_code or ErrorCodes.INT_UNEXPECTED_ERROR,
			context=context,
			status_code=status_code,
		)
