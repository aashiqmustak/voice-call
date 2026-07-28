"""User idle processor for handling silent periods in conversations."""

from pipecat.frames.frames import EndFrame, LLMMessagesAppendFrame, TTSSpeakFrame
from pipecat.processors.frame_processor import FrameDirection
from pipecat.processors.user_idle_processor import UserIdleProcessor

from vox_signal.core.utils import logger

# Constants for idle handling prompts
IDLE_REPEAT_PROMPT = "The user has been quiet. Repeat your last question verbatim."
IDLE_CONTINUE_PROMPT = "The user is still inactive. Ask if they'd like to continue."
IDLE_TIMEOUT_MESSAGE = "I'll leave you for now. Have a nice day!"

# Default timeout for idle detection
DEFAULT_IDLE_TIMEOUT = 15.0


class IdleProcessor:
	"""Handles user idle detection and automatic prompting during conversations."""

	@staticmethod
	async def _handle_user_idle(processor: UserIdleProcessor, retry_count: int = 0) -> bool:
		"""
		Called when user is silent for the configured timeout.

		Implements a retry strategy with progressive engagement:
		- First idle: Repeat the last question
		- Second idle: Ask if they want to continue
		- Third+ idle: End the call gracefully

		Args:
			processor: The user idle processor instance
			retry_count: Number of times the user has been idle

		Returns:
			bool: True if processor should continue, False if ending call

		"""
		if retry_count == 1:
			logger.info("User idle", retry_count=retry_count, action="repeat_question")
			await processor.push_frame(
				LLMMessagesAppendFrame(
					messages=[{"role": "system", "content": IDLE_REPEAT_PROMPT}],
					run_llm=True,
				),
			)
			return True

		if retry_count == 2:
			logger.info("User idle", retry_count=retry_count, action="check_continuation")
			await processor.push_frame(
				LLMMessagesAppendFrame(
					messages=[{"role": "system", "content": IDLE_CONTINUE_PROMPT}],
					run_llm=True,
				),
			)
			return True

		logger.info("User idle", retry_count=retry_count, action="end_call")
		await processor.push_frame(TTSSpeakFrame(IDLE_TIMEOUT_MESSAGE))
		await processor.push_frame(EndFrame(), FrameDirection.UPSTREAM)
		return False

	async def tool(self, timeout: float = DEFAULT_IDLE_TIMEOUT) -> UserIdleProcessor:  # noqa: ASYNC109
		"""
		Create and configure the user idle processor.

		Args:
			timeout: Idle detection timeout in seconds (default: 15.0)

		Returns:
			Configured UserIdleProcessor instance ready for integration

		"""
		processor = UserIdleProcessor(
			callback=self._handle_user_idle,
			timeout=timeout,
		)
		logger.info(
			"IdleProcessor initialized",
			timeout=timeout,
			description="Monitors user speech events for idle detection",
		)
		return processor
