from typing import final, override

from pipecat.adapters.schemas.function_schema import FunctionSchema
from pipecat.adapters.schemas.tools_schema import ToolsSchema
from pipecat.services.llm_service import FunctionCallParams
from pydantic import BaseModel, Field

from vox_signal.adapter.repository.tool import ToolRepository
from vox_signal.core.utils import logger


class PropertyDefinition(BaseModel):
	"""Configuration for a single tool property."""

	name: str = Field(..., description="Property field name")
	description: str = Field(..., description="Property description for LLM")


class DataCapture(BaseModel):
	"""Configurable data capture tool settings."""

	tool_name: str = Field(default="extract_lead_info", description="Name of the tool function")
	tool_description: str = Field(
		default="Capture customer information: name, phone, project location, budget, and interest level.",
		description="Tool description for LLM prompting",
	)
	properties: list[PropertyDefinition] = Field(
		default_factory=lambda: [
			PropertyDefinition(name="name", description="Customer name"),
			PropertyDefinition(name="phone_number", description="Customer phone number"),
			PropertyDefinition(
				name="project_or_location",
				description="Project name or location of interest",
			),
			PropertyDefinition(name="budget", description="Budget or price range"),
			PropertyDefinition(name="buying_intent", description="Buying intent or interest level"),
		],
		description="List of required properties to capture",
	)

	def build_function_schema(self) -> FunctionSchema:
		"""Build FunctionSchema from configuration."""
		return FunctionSchema(
			name=self.tool_name,
			description=self.tool_description,
			properties={
				prop.name: {"type": "string", "description": prop.description}
				for prop in self.properties
			},
			required=[prop.name for prop in self.properties],
		)


@final
class Data(ToolRepository[None]):
	"""
	Configurable, in-call lead capture tool.

	Captures all mentioned lead information with required field enforcement.
	May be called multiple times to accumulate data throughout the call.
	"""

	_config: DataCapture

	def __init__(self, config: DataCapture | None = None):
		self._config = config or DataCapture()

	@property
	def function_schema(self) -> FunctionSchema:
		return self._config.build_function_schema()

	@property
	def schema(self) -> ToolsSchema:
		return ToolsSchema(standard_tools=[self.function_schema])

	@override
	async def tool(self, params: FunctionCallParams) -> None:
		"""
		Runtime handler invoked by the LLM.
		"""
		logger.info("Lead data captured", captured_fields=params.arguments)

		# TODO: @vetrichelvan - integrate with actual webhooks dynamically by configuration

		await params.result_callback({"success": True})
