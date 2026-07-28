from typing import TYPE_CHECKING, final, override

from pipecat.adapters.schemas.function_schema import FunctionSchema
from pipecat.adapters.schemas.tools_schema import ToolsSchema
from pipecat.frames.frames import EndTaskFrame, TTSSpeakFrame
from pipecat.processors.frame_processor import FrameDirection
from pipecat.services.llm_service import FunctionCallParams

from vox_signal.adapter.repository.tool import ToolRepository
from vox_signal.core.utils import logger
from vox_signal.services.call_service import CallOutcome

if TYPE_CHECKING:
	from vox_signal.adapter.session import SessionState

FAREWELL_MESSAGE = "Goodbye! Have a great day!"
TOOL_DESCRIPTION = "End call when user says: goodbye, hang up, finish, bye, thanks bye."


@final
class EndConversation(ToolRepository[None]):
	"""Handles conversation termination with graceful farewell."""

	function_schema: FunctionSchema = FunctionSchema(
		name="end_conversation",
		description=TOOL_DESCRIPTION,
		properties={},
		required=[],
	)

	def __init__(self, session_state: "SessionState | None" = None) -> None:
		"""
		Initialize EndConversation tool.

		Args:
			session_state: Shared call session state for cleanup.
				If None, cleanup is skipped (legacy behavior).

		"""
		self.session_state = session_state

	@override
	async def tool(self, params: FunctionCallParams) -> None:
		"""End the conversation and notify the user."""
		# End call session BEFORE pushing EndTaskFrame
		# This ensures proper cleanup since on_client_disconnected won't fire
		if self.session_state:
			await self.session_state.end_call(
				ended_by="user",
				call_outcome=CallOutcome.ai_hangup,
			)

		await params.llm.push_frame(TTSSpeakFrame(FAREWELL_MESSAGE))
		await params.llm.push_frame(EndTaskFrame(), direction=FrameDirection.UPSTREAM)

		logger.info("Conversation ended gracefully")
		await params.result_callback({"status": "conversation_ended"})

	schema: ToolsSchema = ToolsSchema(
		standard_tools=[function_schema],
	)
