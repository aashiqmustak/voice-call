"""
Service-related exceptions for VoxSignal.

This module defines exceptions for external service interactions:
- AgentServiceException: Agent fetching and configuration errors
- CallServiceException: Call lifecycle management errors
- UploadServiceException: Recording and transcript upload errors
"""

from typing import Any

from vox_signal.core.errors.codes import ErrorCode, ErrorCodes
from vox_signal.exceptions.base import VoxSignalException


class ServiceException(VoxSignalException):
	"""
	Base exception for external service errors.

	Used as a base for all exceptions related to external service
	communication (data-vault, uploader, etc.).
	"""

	_service_name: str | None

	def __init__(
		self,
		message: str,
		error_code: ErrorCode | None = None,
		context: dict[str, Any] | None = None,
		status_code: int | None = None,
		service_name: str | None = None,
	) -> None:
		self._service_name = service_name
		super().__init__(
			message=message,
			error_code=error_code or ErrorCodes.SVC_DATA_VAULT_UNAVAILABLE,
			context={**(context or {}), "service": service_name} if service_name else context,
			status_code=status_code,
		)

	@property
	def service_name(self) -> str | None:
		"""The name of the service that caused the error."""
		return self._service_name


class AgentServiceException(ServiceException):
	"""
	Exception for agent-related service errors.

	Used for:
	- Agent not found
	- Agent fetch failures (network, timeout)
	- Invalid agent configuration

	Example:
		>>> raise AgentServiceException(
		...     message="Agent fetch failed: 404 Not Found",
		...     error_code=ErrorCodes.AGENT_NOT_FOUND,
		...     agent_id="agent:123",
		... )

	"""

	_agent_id: str | None

	def __init__(
		self,
		message: str,
		error_code: ErrorCode | None = None,
		context: dict[str, Any] | None = None,
		status_code: int | None = None,
		agent_id: str | None = None,
	) -> None:
		self._agent_id = agent_id
		ctx = {**(context or {})}
		if agent_id:
			ctx["agent_id"] = agent_id

		super().__init__(
			message=message,
			error_code=error_code or ErrorCodes.AGENT_FETCH_FAILED,
			context=ctx,
			status_code=status_code,
			service_name="data-vault",
		)

	@property
	def agent_id(self) -> str | None:
		"""The agent ID that caused the error."""
		return self._agent_id

	@classmethod
	def not_found(cls, agent_id: str) -> "AgentServiceException":
		"""Create an exception for agent not found."""
		return cls(
			message=f"Agent not found: {agent_id}",
			error_code=ErrorCodes.AGENT_NOT_FOUND,
			agent_id=agent_id,
		)

	@classmethod
	def fetch_failed(
		cls,
		agent_id: str,
		reason: str | None = None,
	) -> "AgentServiceException":
		"""Create an exception for agent fetch failure."""
		msg = f"Failed to fetch agent {agent_id}"
		if reason:
			msg = f"{msg}: {reason}"
		return cls(
			message=msg,
			error_code=ErrorCodes.AGENT_FETCH_FAILED,
			agent_id=agent_id,
		)

	@classmethod
	def fetch_timeout(cls, agent_id: str) -> "AgentServiceException":
		"""Create an exception for agent fetch timeout."""
		return cls(
			message=f"Timeout while fetching agent {agent_id}",
			error_code=ErrorCodes.AGENT_FETCH_TIMEOUT,
			agent_id=agent_id,
		)

	@classmethod
	def invalid_config(
		cls,
		agent_id: str,
		reason: str | None = None,
	) -> "AgentServiceException":
		"""Create an exception for invalid agent configuration."""
		msg = f"Invalid configuration for agent {agent_id}"
		if reason:
			msg = f"{msg}: {reason}"
		return cls(
			message=msg,
			error_code=ErrorCodes.AGENT_CONFIG_INVALID,
			agent_id=agent_id,
		)


class CallServiceException(ServiceException):
	"""
	Exception for call lifecycle service errors.

	Used for:
	- Call creation failures
	- Call update failures
	- Call session not found

	Example:
		>>> raise CallServiceException(
		...     message="Failed to create call session: 503 Service Unavailable",
		...     error_code=ErrorCodes.CALL_CREATION_FAILED,
		...     call_sid="CA123456",
		... )

	"""

	_call_sid: str | None

	def __init__(
		self,
		message: str,
		error_code: ErrorCode | None = None,
		context: dict[str, Any] | None = None,
		status_code: int | None = None,
		call_sid: str | None = None,
	) -> None:
		self._call_sid = call_sid
		ctx = {**(context or {})}
		if call_sid:
			ctx["call_sid"] = call_sid

		super().__init__(
			message=message,
			error_code=error_code or ErrorCodes.CALL_CREATION_FAILED,
			context=ctx,
			status_code=status_code,
			service_name="data-vault",
		)

	@property
	def call_sid(self) -> str | None:
		"""The call SID that caused the error."""
		return self._call_sid

	@classmethod
	def creation_failed(
		cls,
		call_sid: str,
		reason: str | None = None,
	) -> "CallServiceException":
		"""Create an exception for call creation failure."""
		msg = f"Failed to create call session {call_sid}"
		if reason:
			msg = f"{msg}: {reason}"
		return cls(
			message=msg,
			error_code=ErrorCodes.CALL_CREATION_FAILED,
			call_sid=call_sid,
		)

	@classmethod
	def update_failed(
		cls,
		call_sid: str,
		reason: str | None = None,
	) -> "CallServiceException":
		"""Create an exception for call update failure."""
		msg = f"Failed to update call session {call_sid}"
		if reason:
			msg = f"{msg}: {reason}"
		return cls(
			message=msg,
			error_code=ErrorCodes.CALL_UPDATE_FAILED,
			call_sid=call_sid,
		)

	@classmethod
	def not_found(cls, call_sid: str) -> "CallServiceException":
		"""Create an exception for call session not found."""
		return cls(
			message=f"Call session not found: {call_sid}",
			error_code=ErrorCodes.CALL_SESSION_NOT_FOUND,
			call_sid=call_sid,
		)

	@classmethod
	def already_ended(cls, call_sid: str) -> "CallServiceException":
		"""Create an exception for call already ended."""
		return cls(
			message=f"Call already ended: {call_sid}",
			error_code=ErrorCodes.CALL_ALREADY_ENDED,
			call_sid=call_sid,
		)


class UploadServiceException(ServiceException):
	"""
	Exception for upload service errors.

	Used for:
	- Recording upload failures
	- Transcript upload failures

	Example:
		>>> raise UploadServiceException(
		...     message="Recording upload failed: 502 Bad Gateway",
		...     error_code=ErrorCodes.REC_UPLOAD_FAILED,
		...     call_sid="CA123456",
		... )

	"""

	_call_sid: str | None
	_resource_type: str | None

	def __init__(
		self,
		message: str,
		error_code: ErrorCode | None = None,
		context: dict[str, Any] | None = None,
		status_code: int | None = None,
		call_sid: str | None = None,
		resource_type: str | None = None,
	) -> None:
		self._call_sid = call_sid
		self._resource_type = resource_type
		ctx = {**(context or {})}
		if call_sid:
			ctx["call_sid"] = call_sid
		if resource_type:
			ctx["resource_type"] = resource_type

		super().__init__(
			message=message,
			error_code=error_code or ErrorCodes.SVC_UPLOADER_UNAVAILABLE,
			context=ctx,
			status_code=status_code,
			service_name="uploader",
		)

	@property
	def call_sid(self) -> str | None:
		"""The call SID associated with the upload."""
		return self._call_sid

	@property
	def resource_type(self) -> str | None:
		"""The type of resource being uploaded (recording, transcript)."""
		return self._resource_type

	@classmethod
	def recording_failed(
		cls,
		call_sid: str,
		reason: str | None = None,
	) -> "UploadServiceException":
		"""Create an exception for recording upload failure."""
		msg = f"Recording upload failed for call {call_sid}"
		if reason:
			msg = f"{msg}: {reason}"
		return cls(
			message=msg,
			error_code=ErrorCodes.REC_UPLOAD_FAILED,
			call_sid=call_sid,
			resource_type="recording",
		)

	@classmethod
	def transcript_failed(
		cls,
		call_sid: str,
		reason: str | None = None,
	) -> "UploadServiceException":
		"""Create an exception for transcript upload failure."""
		msg = f"Transcript upload failed for call {call_sid}"
		if reason:
			msg = f"{msg}: {reason}"
		return cls(
			message=msg,
			error_code=ErrorCodes.TRANS_UPLOAD_FAILED,
			call_sid=call_sid,
			resource_type="transcript",
		)
