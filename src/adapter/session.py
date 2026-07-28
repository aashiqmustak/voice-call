# pyright: reportImportCycles=false
from datetime import UTC, datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.services.ollama.llm import OLLamaLLMService
from pipecat.services.openrouter.llm import OpenRouterLLMService
from pipecat.services.piper.tts import PiperTTSService
from pipecat.services.whisper.stt import WhisperSTTService

from vox_signal.adapter.tools.metrics import UsageMetrics
from vox_signal.core.utils import logger
from vox_signal.schema import BaseSchema
from vox_signal.schema.shared import SurrealRecord
from vox_signal.services.call_service import (
	CallOutcome,
	CallService,
	UpdateCallSession,
	WebRTCFinalSession,
)

if TYPE_CHECKING:
	from vox_signal.adapter.tools.transcript import TranscriptHandler
	from vox_signal.services.agent_service import RuntimeAgentConfig


class CallType(StrEnum):
	WEBRTC = "webrtc"
	SOCKET = "socket"


class SessionState:
	"""
	Shared state for a call session, accessible by tools and runner.

	This enables proper cleanup whether the call ends gracefully (user says "bye")
	or unexpectedly (browser closed).
	"""

	def __init__(
		self,
		call_sid: str,
		call_type: str = CallType.WEBRTC,
		agent: "RuntimeAgentConfig | None" = None,
	) -> None:
		self.call_sid: str = call_sid
		self.call_type: str = call_type
		self.agent: RuntimeAgentConfig | None = agent
		self.call_service: CallService = CallService()
		self.started_at: datetime | None = None
		self.answered_at: datetime | None = None
		self.transcript_handler: TranscriptHandler | None = None
		self.metrics: UsageMetrics = UsageMetrics()
		self._ended: bool = False

	async def end_call(
		self,
		ended_by: str,
		call_outcome: CallOutcome,
	) -> None:
		"""
		End the call session with proper cleanup.

		This method is idempotent - safe to call multiple times.
		Only the first call will perform cleanup.

		Args:
			ended_by: Who ended the call ("user" or "disconnect")
			call_outcome: The outcome of the call

		"""
		if self._ended:
			logger.info("Call already ended, skipping duplicate end_call")
			return

		self._ended = True
		now = datetime.now(UTC)

		logger.info(
			"Ending call session",
			call_sid=self.call_sid,
			ended_by=ended_by,
			call_outcome=call_outcome,
			call_type=self.call_type,
		)

		if self.call_type == CallType.WEBRTC:
			await self._end_webrtc(now, ended_by, call_outcome)
		else:
			await self._end_socket(ended_by, call_outcome)

		logger.info(
			"Final call metrics",
			call_sid=self.call_sid,
			stt_tokens_spent=self.metrics.stt_characters,
			input_llm_tokens=self.metrics.llm_input_tokens,
			output_llm_tokens=self.metrics.llm_output_tokens,
			tts_tokens_spent=self.metrics.tts_characters,
		)

	async def _end_webrtc(self, now: datetime, ended_by: str, call_outcome: CallOutcome) -> None:
		"""Finalize WebRTC call with full data."""
		duration_seconds: float | None = None
		if self.started_at:
			duration_seconds = (now - self.started_at).total_seconds()

		final_data = WebRTCFinalSession(
			call_sid=self.call_sid,
			agent_id=SurrealRecord(id=self.agent.id.id, tb="web_agent")
			if self.agent
			else SurrealRecord(id="", tb=""),
			started_at=self.started_at,
			call_outcome=call_outcome,
			ended_at=now,
			duration_seconds=duration_seconds,
			ended_by=ended_by,
			stt_tokens_spent=self.metrics.stt_characters,
			input_llm_tokens=self.metrics.llm_input_tokens,
			output_llm_tokens=self.metrics.llm_output_tokens,
			tts_tokens_spent=self.metrics.tts_characters,
		)

		try:
			await self.call_service.create_webrtc(final_data)
		except Exception as e:
			logger.error("Failed to finalize WebRTC call", call_sid=self.call_sid, error=str(e))

	async def _end_socket(self, ended_by: str, call_outcome: str) -> None:
		"""Update socket call with token usage (Twilio/Plivo)."""
		update_data = UpdateCallSession(
			call_sid=self.call_sid,
			call_outcome=CallOutcome(call_outcome) if call_outcome else None,
			ended_by=ended_by,
			stt_tokens_spent=self.metrics.stt_characters,
			input_llm_tokens=self.metrics.llm_input_tokens,
			output_llm_tokens=self.metrics.llm_output_tokens,
			tts_tokens_spent=self.metrics.tts_characters,
		)

		try:
			await self.call_service.update(update_data)
		except Exception as e:
			logger.error("Failed to update call", call_sid=self.call_sid, error=str(e))

	@staticmethod
	async def close() -> None:
		"""
		Close session-specific resources. Call this in finally block.

		Note: HTTP client cleanup is handled by the shared HttpClientManager
		in the application lifespan, so we don't need to close individual
		service clients here.
		"""
		logger.info("SessionState cleanup complete")

	@property
	def is_ended(self) -> bool:
		"""Check if the call has already ended."""
		return self._ended


class TransportConfig(BaseSchema):
	"""Shared configuration for all transports"""

	idle_timeout: float = 15.0
	stt: WhisperSTTService
	llm: OpenRouterLLMService | OLLamaLLMService
	tts: PiperTTSService
	context: LLMContext
	greetings: str = "Hello! How can I assist you today?"
	record: bool = True
	call_sid: str = ""
	session_state: "SessionState | None" = None


class SocketTransportConfig(TransportConfig):
	"""WebSocket-specific config"""

	add_wav_header: bool = False
	serializer_enabled: bool = True


class RTCTransportConfig(TransportConfig):
	"""WebRTC-specific config"""

	session_required: bool = True
