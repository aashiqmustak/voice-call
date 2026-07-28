from abc import ABC, abstractmethod

from pipecat.services.llm_service import FunctionCallParams


class ToolRepository[T](ABC):
	@abstractmethod
	async def tool(self, params: FunctionCallParams) -> T:
		pass
