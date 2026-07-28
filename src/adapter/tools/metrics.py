"""Metrics processor for tracking STT, LLM, and TTS usage."""

import threading
from typing import override

from pipecat.frames.frames import Frame, MetricsFrame, TranscriptionFrame
from pipecat.metrics.metrics import (
	LLMUsageMetricsData,
	TTSUsageMetricsData,
)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

from vox_signal.core.utils import logger


class UsageMetrics:
	"""Container for accumulated usage metrics."""

	def __init__(self) -> None:
		self._lock: threading.Lock = threading.Lock()
		self.stt_characters: int = 0
		self.llm_input_tokens: int = 0
		self.llm_output_tokens: int = 0
		self.tts_characters: int = 0

	def reset(self) -> None:
		"""Reset all metrics to zero."""
		with self._lock:
			self.stt_characters = 0
			self.llm_input_tokens = 0
			self.llm_output_tokens = 0
			self.tts_characters = 0


class MetricsProcessor(FrameProcessor):
	"""
	Processes MetricsFrame to accumulate STT, LLM, and TTS usage.

	This processor captures:
	- LLM: Input tokens (prompt) and output tokens (completion)
	- TTS: Characters synthesized
	"""

	def __init__(self, metrics: UsageMetrics) -> None:
		"""
		Initialize metrics processor.

		Args:
			metrics: Shared UsageMetrics object to accumulate data

		"""
		super().__init__()  # pyright: ignore[reportUnknownMemberType]
		self.metrics: UsageMetrics = metrics

	@override
	async def process_frame(self, frame: Frame, direction: FrameDirection):
		await super().process_frame(frame, direction)
		if isinstance(frame, MetricsFrame):
			for data in frame.data:
				if isinstance(data, LLMUsageMetricsData):
					tokens = data.value
					self.metrics.llm_input_tokens += tokens.prompt_tokens
					self.metrics.llm_output_tokens += tokens.completion_tokens
					logger.debug(
						"LLM usage recorded",
						prompt_tokens=tokens.prompt_tokens,
						completion_tokens=tokens.completion_tokens,
						total_input=self.metrics.llm_input_tokens,
						total_output=self.metrics.llm_output_tokens,
					)
				elif isinstance(data, TTSUsageMetricsData):
					characters = data.value
					self.metrics.tts_characters += characters
					logger.debug(
						"TTS usage recorded",
						characters=characters,
						total=self.metrics.tts_characters,
					)
		await self.push_frame(frame, direction)


class STTMetricsProcessor(FrameProcessor):
	"""
	Processes TranscriptionFrame to accumulate STT usage.

	This processor captures:
	- STT: Characters processed (from transcription)
	"""

	def __init__(self, metrics: UsageMetrics) -> None:
		"""
		Initialize STT metrics processor.

		Args:
			metrics: Shared UsageMetrics object to accumulate data

		"""
		super().__init__()  # pyright: ignore[reportUnknownMemberType]
		self.metrics: UsageMetrics = metrics

	@override
	async def process_frame(self, frame: Frame, direction: FrameDirection):
		await super().process_frame(frame, direction)
		if isinstance(frame, TranscriptionFrame):
			characters = len(frame.text.strip())
			self.metrics.stt_characters += characters
			logger.debug(
				"STT usage recorded",
				characters=characters,
				total=self.metrics.stt_characters,
			)
		await self.push_frame(frame, direction)
