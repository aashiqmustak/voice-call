from pydantic import Field

from .base import BaseSchema


class SurrealRecord(BaseSchema):
	id: str = Field(description="Record identifier")
	tb: str = Field(description="Table name")
