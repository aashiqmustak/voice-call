"""
Error code registry for VoxSignal.

This module defines all error codes used throughout the application.
Each error code includes:
- A unique string identifier
- Default HTTP status code
- User-friendly message (safe for end users)
- Suggested actions for resolution

Error Code Categories:
- AGENT_*  : Agent-related errors (fetching, configuration)
- CALL_*   : Call lifecycle errors (creation, updates, termination)
- CONN_*   : Connection/transport errors (WebRTC, WebSocket)
- REC_*    : Recording-related errors
- TRANS_*  : Transcript-related errors
- SVC_*    : External service errors (data-vault, uploader)
- CFG_*    : Configuration errors
- INT_*    : Internal/unexpected errors
"""

from dataclasses import dataclass
from typing import ClassVar, override


@dataclass(frozen=True, slots=True)
class ErrorCode:
	"""
	Immutable error code definition.

	Attributes:
		code: Unique error identifier (e.g., 'AGENT_NOT_FOUND')
		status_code: HTTP status code to return
		user_message: Human-readable message safe for end users
		suggested_actions: List of actions users can take to resolve the error

	"""

	code: str
	status_code: int
	user_message: str
	suggested_actions: tuple[str, ...]

	@override
	def __hash__(self) -> int:
		return hash(self.code)


class ErrorCodes:
	"""
	Central registry of all error codes.

	Usage:
		from vox_signal.core.errors import ErrorCodes

		error = ErrorCodes.AGENT_NOT_FOUND
		print(error.user_message)  # "The requested agent is not available"

	"""

	# ============================================================================
	# Agent Errors (AGENT_*)
	# ============================================================================

	AGENT_NOT_FOUND: ClassVar[ErrorCode] = ErrorCode(
		code="AGENT_NOT_FOUND",
		status_code=404,
		user_message="The requested agent is not available.",
		suggested_actions=(
			"Verify the agent ID is correct",
			"Ensure the agent has been configured in your organization",
			"Contact support if the issue persists",
		),
	)

	AGENT_FETCH_FAILED: ClassVar[ErrorCode] = ErrorCode(
		code="AGENT_FETCH_FAILED",
		status_code=502,
		user_message="Unable to connect to the agent service. Please try again.",
		suggested_actions=(
			"Wait a moment and retry the call",
			"Check your network connection",
			"Contact support if the issue persists",
		),
	)

	AGENT_FETCH_TIMEOUT: ClassVar[ErrorCode] = ErrorCode(
		code="AGENT_FETCH_TIMEOUT",
		status_code=504,
		user_message="The agent service is taking too long to respond.",
		suggested_actions=(
			"Wait a moment and retry the call",
			"Contact support if the issue persists",
		),
	)

	AGENT_CONFIG_INVALID: ClassVar[ErrorCode] = ErrorCode(
		code="AGENT_CONFIG_INVALID",
		status_code=422,
		user_message="The agent configuration is invalid.",
		suggested_actions=(
			"Review the agent configuration in the dashboard",
			"Ensure all required fields are properly set",
			"Contact support for configuration assistance",
		),
	)

	# ============================================================================
	# Call Lifecycle Errors (CALL_*)
	# ============================================================================

	CALL_CREATION_FAILED: ClassVar[ErrorCode] = ErrorCode(
		code="CALL_CREATION_FAILED",
		status_code=500,
		user_message="Unable to initiate the call. Please try again.",
		suggested_actions=(
			"Wait a moment and retry",
			"Check your network connection",
			"Contact support if the issue persists",
		),
	)

	CALL_SESSION_NOT_FOUND: ClassVar[ErrorCode] = ErrorCode(
		code="CALL_SESSION_NOT_FOUND",
		status_code=404,
		user_message="The call session was not found or has expired.",
		suggested_actions=(
			"The call may have already ended",
			"Start a new call session",
		),
	)

	CALL_ALREADY_ENDED: ClassVar[ErrorCode] = ErrorCode(
		code="CALL_ALREADY_ENDED",
		status_code=409,
		user_message="This call has already been terminated.",
		suggested_actions=("Start a new call if needed",),
	)

	CALL_UPDATE_FAILED: ClassVar[ErrorCode] = ErrorCode(
		code="CALL_UPDATE_FAILED",
		status_code=500,
		user_message="Unable to update call status.",
		suggested_actions=(
			"The call will continue, but status tracking may be affected",
			"Contact support if this happens frequently",
		),
	)

	CALL_DURATION_EXCEEDED: ClassVar[ErrorCode] = ErrorCode(
		code="CALL_DURATION_EXCEEDED",
		status_code=408,
		user_message="The call has exceeded the maximum allowed duration.",
		suggested_actions=(
			"Start a new call if you need to continue the conversation",
			"Contact support to adjust duration limits",
		),
	)

	# ============================================================================
	# Connection Errors (CONN_*)
	# ============================================================================

	CONN_WEBRTC_FAILED: ClassVar[ErrorCode] = ErrorCode(
		code="CONN_WEBRTC_FAILED",
		status_code=503,
		user_message="Unable to establish a voice connection.",
		suggested_actions=(
			"Check your microphone permissions",
			"Ensure you have a stable internet connection",
			"Try refreshing the page",
			"Try a different browser if the issue persists",
		),
	)

	CONN_WEBRTC_TIMEOUT: ClassVar[ErrorCode] = ErrorCode(
		code="CONN_WEBRTC_TIMEOUT",
		status_code=504,
		user_message="Voice connection timed out.",
		suggested_actions=(
			"Check your internet connection",
			"Try refreshing and reconnecting",
		),
	)

	CONN_WEBSOCKET_FAILED: ClassVar[ErrorCode] = ErrorCode(
		code="CONN_WEBSOCKET_FAILED",
		status_code=503,
		user_message="The voice connection was interrupted.",
		suggested_actions=(
			"Check your network connection",
			"The call may automatically reconnect",
			"Refresh the page if the connection doesn't restore",
		),
	)

	CONN_WEBSOCKET_CLOSED: ClassVar[ErrorCode] = ErrorCode(
		code="CONN_WEBSOCKET_CLOSED",
		status_code=410,
		user_message="The connection was closed unexpectedly.",
		suggested_actions=(
			"The call has ended",
			"Start a new call if needed",
		),
	)

	CONN_TWILIO_FAILED: ClassVar[ErrorCode] = ErrorCode(
		code="CONN_TWILIO_FAILED",
		status_code=502,
		user_message="Unable to establish phone connection.",
		suggested_actions=(
			"Verify the phone number is correct",
			"Ensure the number can receive calls",
			"Try again in a few moments",
		),
	)

	CONN_TIMEOUT: ClassVar[ErrorCode] = ErrorCode(
		code="CONN_TIMEOUT",
		status_code=504,
		user_message="The connection timed out.",
		suggested_actions=(
			"Check your internet connection",
			"Wait a moment and try again",
		),
	)

	# ============================================================================
	# Recording Errors (REC_*)
	# ============================================================================

	REC_START_FAILED: ClassVar[ErrorCode] = ErrorCode(
		code="REC_START_FAILED",
		status_code=500,
		user_message="Unable to start call recording.",
		suggested_actions=(
			"The call will continue without recording",
			"Contact support if recording is required",
		),
	)

	REC_UPLOAD_FAILED: ClassVar[ErrorCode] = ErrorCode(
		code="REC_UPLOAD_FAILED",
		status_code=500,
		user_message="Unable to save the call recording.",
		suggested_actions=(
			"The recording may not be available for this call",
			"Contact support if you need the recording",
		),
	)

	REC_PROCESSING_FAILED: ClassVar[ErrorCode] = ErrorCode(
		code="REC_PROCESSING_FAILED",
		status_code=500,
		user_message="Recording processing encountered an error.",
		suggested_actions=(
			"The recording may be partially available",
			"Contact support for assistance",
		),
	)

	# ============================================================================
	# Transcript Errors (TRANS_*)
	# ============================================================================

	TRANS_UPLOAD_FAILED: ClassVar[ErrorCode] = ErrorCode(
		code="TRANS_UPLOAD_FAILED",
		status_code=500,
		user_message="Unable to save the call transcript.",
		suggested_actions=(
			"The transcript may not be available for this call",
			"Contact support if you need the transcript",
		),
	)

	TRANS_PROCESSING_FAILED: ClassVar[ErrorCode] = ErrorCode(
		code="TRANS_PROCESSING_FAILED",
		status_code=500,
		user_message="Transcript processing encountered an error.",
		suggested_actions=(
			"The transcript may be incomplete",
			"Contact support for assistance",
		),
	)

	# ============================================================================
	# External Service Errors (SVC_*)
	# ============================================================================

	SVC_DATA_VAULT_UNAVAILABLE: ClassVar[ErrorCode] = ErrorCode(
		code="SVC_DATA_VAULT_UNAVAILABLE",
		status_code=502,
		user_message="A required service is temporarily unavailable.",
		suggested_actions=(
			"Wait a moment and try again",
			"Contact support if the issue persists",
		),
	)

	SVC_DATA_VAULT_TIMEOUT: ClassVar[ErrorCode] = ErrorCode(
		code="SVC_DATA_VAULT_TIMEOUT",
		status_code=504,
		user_message="A required service is taking too long to respond.",
		suggested_actions=(
			"Wait a moment and try again",
			"Contact support if the issue persists",
		),
	)

	SVC_UPLOADER_UNAVAILABLE: ClassVar[ErrorCode] = ErrorCode(
		code="SVC_UPLOADER_UNAVAILABLE",
		status_code=502,
		user_message="The file upload service is temporarily unavailable.",
		suggested_actions=(
			"Files may not be saved for this session",
			"Contact support if this happens frequently",
		),
	)

	SVC_LLM_UNAVAILABLE: ClassVar[ErrorCode] = ErrorCode(
		code="SVC_LLM_UNAVAILABLE",
		status_code=502,
		user_message="The AI service is temporarily unavailable.",
		suggested_actions=(
			"Wait a moment and try again",
			"Contact support if the issue persists",
		),
	)

	SVC_STT_UNAVAILABLE: ClassVar[ErrorCode] = ErrorCode(
		code="SVC_STT_UNAVAILABLE",
		status_code=502,
		user_message="Speech recognition service is unavailable.",
		suggested_actions=(
			"The system may not be able to understand speech",
			"Try again later",
		),
	)

	SVC_TTS_UNAVAILABLE: ClassVar[ErrorCode] = ErrorCode(
		code="SVC_TTS_UNAVAILABLE",
		status_code=502,
		user_message="Voice synthesis service is unavailable.",
		suggested_actions=(
			"The system may not be able to speak",
			"Try again later",
		),
	)

	SVC_RATE_LIMITED: ClassVar[ErrorCode] = ErrorCode(
		code="SVC_RATE_LIMITED",
		status_code=429,
		user_message="Too many requests. Please slow down.",
		suggested_actions=(
			"Wait a moment before trying again",
			"Reduce the frequency of requests",
		),
	)

	SVC_UNAVAILABLE: ClassVar[ErrorCode] = ErrorCode(
		code="SVC_UNAVAILABLE",
		status_code=503,
		user_message="The service is temporarily unavailable.",
		suggested_actions=(
			"Wait a moment and try again",
			"Contact support if the issue persists",
		),
	)

	# ============================================================================
	# Configuration Errors (CFG_*)
	# ============================================================================

	CFG_MISSING_REQUIRED: ClassVar[ErrorCode] = ErrorCode(
		code="CFG_MISSING_REQUIRED",
		status_code=500,
		user_message="A service configuration error occurred.",
		suggested_actions=("Contact support - this is a server configuration issue",),
	)

	CFG_INVALID_VALUE: ClassVar[ErrorCode] = ErrorCode(
		code="CFG_INVALID_VALUE",
		status_code=500,
		user_message="A service configuration error occurred.",
		suggested_actions=("Contact support - this is a server configuration issue",),
	)

	CFG_DATA_VAULT_URL_MISSING: ClassVar[ErrorCode] = ErrorCode(
		code="CFG_DATA_VAULT_URL_MISSING",
		status_code=500,
		user_message="Required service configuration is missing.",
		suggested_actions=("Contact support - server configuration needs attention",),
	)

	# ============================================================================
	# Internal Errors (INT_*)
	# ============================================================================

	INT_UNEXPECTED_ERROR: ClassVar[ErrorCode] = ErrorCode(
		code="INT_UNEXPECTED_ERROR",
		status_code=500,
		user_message="An unexpected error occurred.",
		suggested_actions=(
			"Please try again",
			"Contact support if the issue persists",
		),
	)

	INT_PIPELINE_ERROR: ClassVar[ErrorCode] = ErrorCode(
		code="INT_PIPELINE_ERROR",
		status_code=500,
		user_message="An error occurred during call processing.",
		suggested_actions=(
			"The call may have been interrupted",
			"Please try starting a new call",
		),
	)

	INT_VALIDATION_ERROR: ClassVar[ErrorCode] = ErrorCode(
		code="INT_VALIDATION_ERROR",
		status_code=422,
		user_message="The provided data is invalid.",
		suggested_actions=(
			"Check the input data and try again",
			"Refer to the API documentation for required fields",
		),
	)

	# ============================================================================
	# Lookup Methods
	# ============================================================================

	_code_map: ClassVar[dict[str, ErrorCode] | None] = None

	@classmethod
	def _build_code_map(cls) -> dict[str, ErrorCode]:
		"""Build a map of code strings to ErrorCode instances."""
		if cls._code_map is None:
			cls._code_map = {}
			for attr_name in dir(cls):
				attr = getattr(cls, attr_name)
				if isinstance(attr, ErrorCode):
					cls._code_map[attr.code] = attr
		return cls._code_map

	@classmethod
	def get(cls, code: str) -> ErrorCode | None:
		"""
		Look up an ErrorCode by its string code.

		Args:
			code: The error code string (e.g., 'AGENT_NOT_FOUND')

		Returns:
			The ErrorCode instance if found, None otherwise

		"""
		code_map = cls._build_code_map()
		return code_map.get(code)

	@classmethod
	def get_or_default(cls, code: str) -> ErrorCode:
		"""
		Look up an ErrorCode by its string code, returning INT_UNEXPECTED_ERROR if not found.

		Args:
			code: The error code string

		Returns:
			The ErrorCode instance if found, INT_UNEXPECTED_ERROR otherwise

		"""
		return cls.get(code) or cls.INT_UNEXPECTED_ERROR
