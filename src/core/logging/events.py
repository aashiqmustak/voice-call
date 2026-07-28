"""
Audit event types for VoxSignal telephony operations.

This module defines all audit event types used for compliance and security tracking.
Only critical operations are logged for audit purposes to minimize noise while
maintaining full accountability.

Event Categories:
- CALL_*      : Call lifecycle events (initiated, connected, ended, failed)
- RECORDING_* : Recording events (started, uploaded, failed)
- TRANSCRIPT_*: Transcript events (uploaded, failed)
- AGENT_*     : Agent configuration events (fetch success/failure)

Usage:
	from vox_signal.core.logging.audit import AuditEventTypes

	event_type = AuditEventTypes.CALL_INITIATED
	print(event_type)  # "call.initiated"

"""

from enum import StrEnum


class AuditEventTypes(StrEnum):
	"""
	Audit event type enumeration.

	These event types are used to categorize audit log entries for
	filtering and analysis in logging infrastructure (e.g., Loki, ELK).
	"""

	# =========================================================================
	# Call Lifecycle Events
	# =========================================================================

	CALL_INITIATED = "call.initiated"
	"""Call session created and starting. Logged when a new call begins."""

	CALL_CONNECTED = "call.connected"
	"""Call successfully connected (first assistant response). Marks billable start."""

	CALL_ENDED = "call.ended"
	"""Call completed normally. Includes duration and outcome."""

	CALL_FAILED = "call.failed"
	"""Call failed to connect or encountered critical error."""

	# =========================================================================
	# Recording Events
	# =========================================================================

	RECORDING_STARTED = "recording.started"
	"""Recording started for a call. Logged when recording is enabled."""

	RECORDING_UPLOADED = "recording.uploaded"
	"""Recording successfully uploaded to storage."""

	RECORDING_FAILED = "recording.failed"
	"""Recording upload or processing failed."""

	# =========================================================================
	# Transcript Events
	# =========================================================================

	TRANSCRIPT_UPLOADED = "transcript.uploaded"
	"""Transcript successfully uploaded to storage."""

	TRANSCRIPT_FAILED = "transcript.failed"
	"""Transcript upload or processing failed."""

	# =========================================================================
	# Agent Events
	# =========================================================================

	AGENT_FETCH_SUCCESS = "agent.fetch_success"
	"""Agent configuration successfully fetched from data-vault."""

	AGENT_FETCH_FAILED = "agent.fetch_failed"
	"""Agent configuration fetch failed."""


class AuditStatus(StrEnum):
	"""
	Audit action status enumeration.
	"""

	SUCCESS = "success"
	FAILURE = "failure"
