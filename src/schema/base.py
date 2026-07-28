"""
Base schema definitions for VoxSignal API.

This module provides:
- BaseSchema: Base Pydantic model with camelCase aliasing
- BaseResponseSchema: Standard API response structure
- ErrorDebugInfo: Debug information for development
- ErrorDetail: Enhanced error details with suggested actions
"""

from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from vox_signal.core.constants import StatusEnum


class BaseSchema(BaseModel):
	"""
	Base schema with camelCase field aliasing.

	All API schemas should inherit from this to ensure consistent
	field naming (snake_case in Python, camelCase in JSON).
	"""

	model_config: ClassVar[ConfigDict] = ConfigDict(
		populate_by_name=True,
		arbitrary_types_allowed=True,
		use_enum_values=True,
		alias_generator=to_camel,
		from_attributes=True,
		validate_default=False,
	)


class ErrorDebugInfo(BaseSchema):
	"""
	Debug information included in error responses during development.

	This information is only included when DEBUG mode is enabled.
	It should never be exposed in production environments.

	Attributes:
		technical_details: Technical error message for debugging
		context: Additional context about the error (non-sensitive)
		trace_id: Request trace ID for log correlation

	"""

	technical_details: str | None = Field(
		default=None,
		description="Technical error message for debugging",
	)
	context: dict[str, Any] | None = Field(
		default=None,
		description="Additional context for debugging",
	)
	trace_id: str | None = Field(
		default=None,
		description="Request trace ID for log correlation",
	)


class ErrorDetail(BaseSchema):
	"""
	Enhanced API error with user-friendly information.

	This structure provides:
	- A unique error code for programmatic handling
	- Suggested actions for users to resolve the error
	- Debug information (only in development)

	Attributes:
		code: Unique error code (e.g., 'AGENT_NOT_FOUND')
		suggested_actions: List of actions users can take
		debug: Debug information (only included in development)

	Example:
		{
			"code": "AGENT_NOT_FOUND",
			"suggestedActions": [
				"Verify the agent ID is correct",
				"Contact support if the issue persists"
			],
			"debug": {
				"technicalDetails": "HTTP 404 from data-vault",
				"context": {"agent_id": "agent:123"},
				"traceId": "abc-123-def"
			}
		}

	"""

	code: str = Field(
		description="Unique error code for programmatic handling",
	)
	suggested_actions: list[str] = Field(
		default_factory=list,
		description="List of actions users can take to resolve the error",
	)
	debug: ErrorDebugInfo | None = Field(
		default=None,
		description="Debug information (only in development mode)",
	)


class BaseResponseSchema[T](BaseSchema):
	"""
	Standard API response schema.

	All API responses follow this structure for consistency.

	Attributes:
		status: Response status ('success', 'failure', 'pending')
		message: Human-readable message describing the result
		data: Response payload (type varies by endpoint)
		error: Error details (only present on failure)

	Success Response Example:
		{
			"status": "success",
			"message": "Agent retrieved successfully",
			"data": {"id": "agent:123", "name": "Sales Bot"}
		}

	Error Response Example:
		{
			"status": "failure",
			"message": "The requested agent is not available.",
			"error": {
				"code": "AGENT_NOT_FOUND",
				"suggestedActions": ["Verify the agent ID is correct"],
				"debug": null
			}
		}

	"""

	status: StatusEnum = Field(
		description="Response status",
	)
	message: str = Field(
		description="Human-readable message",
	)
	data: T | None = Field(
		default=None,
		description="Response payload",
	)
	error: ErrorDetail | None = Field(
		default=None,
		description="Error details (only present on failure)",
	)
