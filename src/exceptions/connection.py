"""
Connection-related exceptions for VoxSignal.

This module defines exceptions for connection/transport errors:
- WebRTCConnectionException: WebRTC connection failures
- WebSocketConnectionException: WebSocket connection failures
- TwilioConnectionException: Twilio telephony connection failures
"""

from typing import Any

from vox_signal.core.errors.codes import ErrorCode, ErrorCodes
from vox_signal.exceptions.base import VoxSignalException


class ConnectionException(VoxSignalException):
	"""
	Base exception for connection/transport errors.

	Used as a base for all exceptions related to establishing
	or maintaining connections (WebRTC, WebSocket, Twilio).
	"""

	_connection_type: str | None

	def __init__(
		self,
		message: str,
		error_code: ErrorCode | None = None,
		context: dict[str, Any] | None = None,
		status_code: int | None = None,
		connection_type: str | None = None,
	) -> None:
		self._connection_type = connection_type
		super().__init__(
			message=message,
			error_code=error_code or ErrorCodes.CONN_WEBSOCKET_FAILED,
			context={**(context or {}), "connection_type": connection_type}
			if connection_type
			else context,
			status_code=status_code,
		)

	@property
	def connection_type(self) -> str | None:
		"""The type of connection that failed."""
		return self._connection_type


class WebRTCConnectionException(ConnectionException):
	"""
	Exception for WebRTC connection errors.

	Used for:
	- WebRTC offer/answer negotiation failures
	- ICE connection failures
	- Media stream failures
	- WebRTC timeouts

	Example:
		>>> raise WebRTCConnectionException(
		...     message="ICE connection failed: timeout",
		...     error_code=ErrorCodes.CONN_WEBRTC_TIMEOUT,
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
			error_code=error_code or ErrorCodes.CONN_WEBRTC_FAILED,
			context=ctx,
			status_code=status_code,
			connection_type="webrtc",
		)

	@property
	def call_sid(self) -> str | None:
		"""The call SID associated with the connection."""
		return self._call_sid

	@classmethod
	def connection_failed(
		cls,
		reason: str | None = None,
		call_sid: str | None = None,
	) -> "WebRTCConnectionException":
		"""Create an exception for WebRTC connection failure."""
		msg = "WebRTC connection failed"
		if reason:
			msg = f"{msg}: {reason}"
		return cls(
			message=msg,
			error_code=ErrorCodes.CONN_WEBRTC_FAILED,
			call_sid=call_sid,
		)

	@classmethod
	def timeout(cls, call_sid: str | None = None) -> "WebRTCConnectionException":
		"""Create an exception for WebRTC connection timeout."""
		return cls(
			message="WebRTC connection timed out",
			error_code=ErrorCodes.CONN_WEBRTC_TIMEOUT,
			call_sid=call_sid,
		)


class WebSocketConnectionException(ConnectionException):
	"""
	Exception for WebSocket connection errors.

	Used for:
	- WebSocket connection failures
	- WebSocket disconnections
	- WebSocket protocol errors

	Example:
		>>> raise WebSocketConnectionException(
		...     message="WebSocket connection closed unexpectedly",
		...     error_code=ErrorCodes.CONN_WEBSOCKET_CLOSED,
		...     call_sid="CA123456",
		... )

	"""

	_call_sid: str | None
	_stream_id: str | None

	def __init__(
		self,
		message: str,
		error_code: ErrorCode | None = None,
		context: dict[str, Any] | None = None,
		status_code: int | None = None,
		call_sid: str | None = None,
		stream_id: str | None = None,
	) -> None:
		self._call_sid = call_sid
		self._stream_id = stream_id
		ctx = {**(context or {})}
		if call_sid:
			ctx["call_sid"] = call_sid
		if stream_id:
			ctx["stream_id"] = stream_id

		super().__init__(
			message=message,
			error_code=error_code or ErrorCodes.CONN_WEBSOCKET_FAILED,
			context=ctx,
			status_code=status_code,
			connection_type="websocket",
		)

	@property
	def call_sid(self) -> str | None:
		"""The call SID associated with the connection."""
		return self._call_sid

	@property
	def stream_id(self) -> str | None:
		"""The stream ID associated with the connection."""
		return self._stream_id

	@classmethod
	def connection_failed(
		cls,
		reason: str | None = None,
		call_sid: str | None = None,
		stream_id: str | None = None,
	) -> "WebSocketConnectionException":
		"""Create an exception for WebSocket connection failure."""
		msg = "WebSocket connection failed"
		if reason:
			msg = f"{msg}: {reason}"
		return cls(
			message=msg,
			error_code=ErrorCodes.CONN_WEBSOCKET_FAILED,
			call_sid=call_sid,
			stream_id=stream_id,
		)

	@classmethod
	def closed(
		cls,
		call_sid: str | None = None,
		stream_id: str | None = None,
	) -> "WebSocketConnectionException":
		"""Create an exception for WebSocket connection closed."""
		return cls(
			message="WebSocket connection closed unexpectedly",
			error_code=ErrorCodes.CONN_WEBSOCKET_CLOSED,
			call_sid=call_sid,
			stream_id=stream_id,
		)


class TwilioConnectionException(ConnectionException):
	"""
	Exception for Twilio telephony connection errors.

	Used for:
	- Twilio API call failures
	- Phone connection failures
	- Twilio stream errors

	Example:
		>>> raise TwilioConnectionException(
		...     message="Failed to initiate Twilio call: invalid phone number",
		...     error_code=ErrorCodes.CONN_TWILIO_FAILED,
		...     call_sid="CA123456",
		...     phone_number="+1234567890",
		... )

	"""

	_call_sid: str | None
	_phone_number: str | None

	def __init__(
		self,
		message: str,
		error_code: ErrorCode | None = None,
		context: dict[str, Any] | None = None,
		status_code: int | None = None,
		call_sid: str | None = None,
		phone_number: str | None = None,
	) -> None:
		self._call_sid = call_sid
		self._phone_number = phone_number
		ctx = {**(context or {})}
		if call_sid:
			ctx["call_sid"] = call_sid
		if phone_number:
			# Mask phone number for privacy (show last 4 digits)
			masked = f"****{phone_number[-4:]}" if len(phone_number) >= 4 else "****"
			ctx["phone_number"] = masked

		super().__init__(
			message=message,
			error_code=error_code or ErrorCodes.CONN_TWILIO_FAILED,
			context=ctx,
			status_code=status_code,
			connection_type="twilio",
		)

	@property
	def call_sid(self) -> str | None:
		"""The call SID associated with the connection."""
		return self._call_sid

	@property
	def phone_number(self) -> str | None:
		"""The phone number involved (may be masked)."""
		return self._phone_number

	@classmethod
	def call_failed(
		cls,
		reason: str | None = None,
		call_sid: str | None = None,
		phone_number: str | None = None,
	) -> "TwilioConnectionException":
		"""Create an exception for Twilio call failure."""
		msg = "Failed to establish phone connection"
		if reason:
			msg = f"{msg}: {reason}"
		return cls(
			message=msg,
			error_code=ErrorCodes.CONN_TWILIO_FAILED,
			call_sid=call_sid,
			phone_number=phone_number,
		)
