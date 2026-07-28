from typing import TYPE_CHECKING, override

from openai.types.chat import (
	ChatCompletionAssistantMessageParam,
	ChatCompletionDeveloperMessageParam,
	ChatCompletionFunctionMessageParam,
	ChatCompletionSystemMessageParam,
	ChatCompletionToolMessageParam,
	ChatCompletionUserMessageParam,
)
from pipecat.adapters.schemas.tools_schema import ToolsSchema
from pipecat.processors.aggregators.llm_context import LLMContext, LLMSpecificMessage
from pipecat.services.ollama.llm import OLLamaLLMService
from pipecat.services.openrouter.llm import OpenRouterLLMService

from vox_signal.adapter.repository import LLMRepository
from vox_signal.adapter.tools.data import Data
from vox_signal.adapter.tools.end_call import EndConversation
from vox_signal.core.config import settings

if TYPE_CHECKING:
	from vox_signal.adapter.session import SessionState

# Initialize stateless tools as singletons
_data_tool = Data()


class OpenRouterAdapter(LLMRepository):
	@override
	@staticmethod
	async def setup(
		model: str,
		session_state: "SessionState | None" = None,
	) -> OpenRouterLLMService | OLLamaLLMService:
		"""
		Set up LLM service with registered tools.

		Args:
			model: The model name to use
			session_state: Shared call session state for EndConversation tool

		"""
		llm: OpenRouterLLMService | OLLamaLLMService
		if settings.bot.OPENROUTER_API_KEY != "":
			llm = OpenRouterLLMService(
				api_key=settings.bot.OPENROUTER_API_KEY,
				model=model,
			)
		else:
			llm = OLLamaLLMService(
				model=model,
			)

		# Create EndConversation per-call with session state
		end_call_tool = EndConversation(session_state=session_state)

		llm.register_function(  # pyright: ignore[reportUnknownMemberType]
			_data_tool.function_schema.name,
			_data_tool.tool,
		)
		llm.register_function(  # pyright: ignore[reportUnknownMemberType]
			end_call_tool.function_schema.name,
			end_call_tool.tool,
		)

		return llm

	@override
	@staticmethod
	def context(
		prompt: str,
		*,
		greetings: str | None = None,
	) -> LLMContext:
		messages: list[
			ChatCompletionDeveloperMessageParam
			| ChatCompletionSystemMessageParam
			| ChatCompletionUserMessageParam
			| ChatCompletionAssistantMessageParam
			| ChatCompletionToolMessageParam
			| ChatCompletionFunctionMessageParam
			| LLMSpecificMessage
		] = [
			ChatCompletionSystemMessageParam(
				role="system",
				content=prompt,
			),
		]

		if greetings:
			messages.append(
				ChatCompletionSystemMessageParam(
					role="system",
					content=greetings,
				),
			)

		return LLMContext(
			messages=messages,
			tools=ToolsSchema(
				standard_tools=[
					_data_tool.function_schema,
					EndConversation.function_schema,
				],
			),
		)
