"""Audit Logger for VoxSignal telephony operations."""

import uuid
from datetime import UTC, datetime
from typing import Any

import structlog

from vox_signal.core.logging.events import AuditEventTypes, AuditStatus
from vox_signal.core.middlewares.trace import get_trace_id


def _generate_audit_id() -> str:
	"""Generate a unique audit event ID."""
	timestamp = int(datetime.now(UTC).timestamp() * 1000)
	unique = uuid.uuid4().hex[:8]
	return f"audit_{timestamp}_{unique}"


class AuditLogger:
	"""Audit Logger for compliance and security tracking via structlog."""

	def __init__(self) -> None:
		self._logger: structlog.stdlib.BoundLogger = structlog.get_logger("audit")

	@staticmethod
	def _build_record(
		event_type: str,
		success: bool,
		*,
		call_sid: str | None = None,
		agent_id: str | None = None,
		recording_id: str | None = None,
		transcript_id: str | None = None,
		metadata: dict[str, Any] | None = None,
	) -> dict[str, Any]:
		"""Build the audit record dict."""
		record: dict[str, Any] = {
			"audit": True,
			"audit_id": _generate_audit_id(),
			"event_type": event_type,
			"timestamp": datetime.now(UTC).isoformat(),
			"status": AuditStatus.SUCCESS if success else AuditStatus.FAILURE,
		}

		if trace_id := get_trace_id():
			record["trace_id"] = trace_id
		if call_sid:
			record["call_sid"] = call_sid
		if agent_id:
			record["agent_id"] = agent_id
		if recording_id:
			record["recording_id"] = recording_id
		if transcript_id:
			record["transcript_id"] = transcript_id
		if metadata:
			record["metadata"] = metadata

		return record

	def log(
		self,
		event_type: AuditEventTypes | str,
		success: bool,
		*,
		call_sid: str | None = None,
		agent_id: str | None = None,
		recording_id: str | None = None,
		transcript_id: str | None = None,
		metadata: dict[str, Any] | None = None,
	) -> None:
		"""Log an audit event."""
		record = self._build_record(
			str(event_type),
			success,
			call_sid=call_sid,
			agent_id=agent_id,
			recording_id=recording_id,
			transcript_id=transcript_id,
			metadata=metadata,
		)
		self._logger.info("Audit event", **record)

	def call_event(
		self,
		event_type: AuditEventTypes | str,
		call_sid: str,
		success: bool,
		*,
		agent_id: str | None = None,
		metadata: dict[str, Any] | None = None,
	) -> None:
		"""Log a call lifecycle event."""
		self.log(
			event_type,
			success,
			call_sid=call_sid,
			agent_id=agent_id,
			metadata=metadata,
		)

	def recording_event(
		self,
		event_type: AuditEventTypes | str,
		call_sid: str,
		success: bool,
		*,
		recording_id: str | None = None,
		metadata: dict[str, Any] | None = None,
	) -> None:
		"""Log a recording event."""
		self.log(
			event_type,
			success,
			call_sid=call_sid,
			recording_id=recording_id,
			metadata=metadata,
		)

	def transcript_event(
		self,
		event_type: AuditEventTypes | str,
		call_sid: str,
		success: bool,
		*,
		transcript_id: str | None = None,
		metadata: dict[str, Any] | None = None,
	) -> None:
		"""Log a transcript event."""
		self.log(
			event_type,
			success,
			call_sid=call_sid,
			transcript_id=transcript_id,
			metadata=metadata,
		)

	@staticmethod
	def mask_phone(phone: str) -> str:
		"""Mask phone number for privacy (show last 4 digits)."""
		return f"****{phone[-4:]}" if len(phone) >= 4 else "****"


# Singleton instance
audit_logger = AuditLogger()
