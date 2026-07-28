# pyright: reportImportCycles=false, reportUnusedFunction = false
from datetime import UTC, datetime
from typing import Any

import aiohttp
from pipecat.audio.turn.smart_turn.local_smart_turn_v3 import LocalSmartTurnAnalyzerV3
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.audio.vad.vad_analyzer import VADParams
from pipecat.frames.frames import LLMRunFrame
from pipecat.observers.loggers.user_bot_latency_log_observer import UserBotLatencyLogObserver
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineParams, PipelineTask
from pipecat.processors.aggregators.llm_response_universal import (
	AssistantTurnStoppedMessage,
	LLMAssistantAggregator,
	LLMContextAggregatorPair,
	LLMUserAggregator,
	LLMUserAggregatorParams,
	UserTurnStoppedMessage,
)
from pipecat.processors.frameworks.rtvi import RTVIConfig, RTVIProcessor
from pipecat.transports.base_transport import BaseTransport
from pipecat.turns.user_stop import BaseUserTurnStopStrategy
from pipecat.turns.user_stop.turn_analyzer_user_turn_stop_strategy import (
	TurnAnalyzerUserTurnStopStrategy,
)
from pipecat.turns.user_turn_strategies import UserTurnStrategies

from vox_signal.adapter.session import (
	CallType,
	RTCTransportConfig,
	SessionState,
	SocketTransportConfig,
	TransportConfig,
)
from vox_signal.adapter.tools.idle import IdleProcessor
from vox_signal.adapter.tools.metrics import MetricsProcessor, STTMetricsProcessor
from vox_signal.adapter.tools.transcript import TranscriptHandler
from vox_signal.core.utils import logger
from vox_signal.schema.shared import SurrealRecord
from vox_signal.services.call_service import CallOutcome

_TURN_ANALYZER = LocalSmartTurnAnalyzerV3()
_DEFAULT_AGENT = SurrealRecord(id="agent", tb="web_agent")


class VoxRunner:
	"""Unified pipeline runner for Socket and RTC transports"""

	def __init__(self) -> None:
		self.session: aiohttp.ClientSession | None = None

	async def run(
		self,
		transport: BaseTransport,
		config: TransportConfig | SocketTransportConfig | RTCTransportConfig,
	) -> None:
		"""
		Run Pipecat pipeline with streaming transcription enabled.
		"""
		transcript_handler: TranscriptHandler = TranscriptHandler()

		# Use session state from config (created in RTCTask) or create fallback
		use_rtvi = isinstance(config, SocketTransportConfig)
		if config.session_state:
			session_state = config.session_state
		elif use_rtvi:
			session_state = SessionState(config.call_sid, call_type=CallType.SOCKET)
		else:
			session_state = SessionState(config.call_sid, call_type=CallType.WEBRTC)
		session_state.transcript_handler = transcript_handler

		if not use_rtvi:
			self.session = aiohttp.ClientSession()

		try:
			context_aggregator = LLMContextAggregatorPair(
				config.context,
				user_params=LLMUserAggregatorParams(
					vad_analyzer=SileroVADAnalyzer(
						params=VADParams(
							stop_secs=0.2,
							start_secs=0.2,
						),
					),
					user_turn_strategies=UserTurnStrategies(
						stop=[
							TurnAnalyzerUserTurnStopStrategy(
								turn_analyzer=_TURN_ANALYZER,
							),
						],
					),
				),
			)

			# Create metrics processor
			metrics_processor = MetricsProcessor(session_state.metrics)
			stt_metrics_processor = STTMetricsProcessor(session_state.metrics)

			pipeline = Pipeline(
				[
					transport.input(),
					config.stt,
					stt_metrics_processor,
					await IdleProcessor().tool(timeout=config.idle_timeout),
					context_aggregator.user(),
					*([RTVIProcessor(config=RTVIConfig(config=[]))] if use_rtvi else []),
					config.llm,
					config.tts,
					metrics_processor,  # Add metrics processor after TTS
					transport.output(),
					context_aggregator.assistant(),
				],
			)

			task = PipelineTask(
				pipeline,
				params=PipelineParams(
					enable_metrics=True,
					allow_interruptions=True,
					enable_usage_metrics=True,
				),
				observers=[
					UserBotLatencyLogObserver(),
				],
				enable_rtvi=use_rtvi,
				enable_turn_tracking=True,
				enable_tracing=True,
			)

			runner = PipelineRunner(
				handle_sigint=False,
				force_gc=True,
			)

			@transport.event_handler("on_client_connected")
			async def on_client_connected(*_args: Any, **_kwargs: Any):
				logger.info("Pipecat client connected")

				now = datetime.now(UTC)
				session_state.started_at = now
				session_state.answered_at = now

				await task.queue_frame(LLMRunFrame())

			@context_aggregator.user().event_handler("on_user_turn_stopped")
			async def on_user_turn_stopped(
				_: LLMUserAggregator,
				__: BaseUserTurnStopStrategy,  # pyright: ignore[reportUnusedParameter]
				message: UserTurnStoppedMessage,
			):
				"""Handle user turn stopped event."""
				logger.debug("User turn completed")
				if message.content:
					await transcript_handler.handle_transcript(role="user", content=message.content)

			@context_aggregator.assistant().event_handler("on_assistant_turn_stopped")
			async def on_assistant_turn_stopped(
				_: LLMAssistantAggregator,
				message: AssistantTurnStoppedMessage,
			):
				"""Handle assistant turn stopped event."""
				logger.debug("Assistant turn completed")
				if message.content:
					await transcript_handler.handle_transcript(
						role="assistant",
						content=message.content,
					)

			@transport.event_handler("on_client_disconnected")
			async def on_client_disconnected(
				*_args: Any,
				**_kwargs: Any,
			):
				logger.info("Pipecat client disconnected")

				transcript = transcript_handler.transcript()
				if transcript:
					logger.info("Transcript", transcript=transcript)

				# Only handle unexpected disconnects (browser closed)
				# Graceful endings (user says "bye") are handled by EndConversation tool
				if not session_state.is_ended:
					await session_state.end_call(
						ended_by="disconnect",
						call_outcome=CallOutcome.human_hangup,
					)

				if session_state.transcript_handler:
					session_state.transcript_handler.clear()
				await task.cancel()

			await runner.run(task)

		finally:
			# Clean up all resources
			if self.session:
				await self.session.close()
				self.session = None

			# Close session state resources (recorder + call service)
			await session_state.close()

			logger.info("VoxRunner cleanup complete")
