from abc import ABC, abstractmethod

from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.services.ollama.llm import OLLamaLLMService
from pipecat.services.openrouter.llm import OpenRouterLLMService


class LLMRepository(ABC):
	@staticmethod
	@abstractmethod
	async def setup(model: str) -> OpenRouterLLMService | OLLamaLLMService:
		pass

	@staticmethod
	@abstractmethod
	def context(
		prompt: str,
		*,
		greetings: str | None = None,
	) -> LLMContext:
		pass
