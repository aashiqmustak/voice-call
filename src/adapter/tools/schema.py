from datetime import datetime
from enum import StrEnum

from pydantic import Field

from vox_signal.schema.base import BaseSchema
from vox_signal.schema.shared import SurrealRecord


class UploadStatus(StrEnum):
	"""Upload status enumeration."""

	pending = "pending"
	completed = "completed"
	failed = "failed"


class BaseUploadData(BaseSchema):
	"""Base upload response data."""

	call_sid: str = Field(description="Call session identifier")
	upload_status: UploadStatus = Field(description="Upload status")
	uploaded_at: datetime | None = Field(None, description="Upload timestamp")
	error: str | None = Field(None, description="Error message if failed")
	error_code: str | None = Field(None, description="Error code if failed")


class RecordingUploadData(BaseUploadData):
	"""Recording upload response data."""

	id: SurrealRecord = Field(description="Recording identifier")


class TranscriptUploadData(BaseUploadData):
	"""Transcript upload response data."""

	id: SurrealRecord = Field(description="Transcript identifier")


class ResponseStatus(StrEnum):
	"""Response status enumeration."""

	success = "success"
	error = "error"


class BaseUploadResponse(BaseSchema):
	"""Base upload service response."""

	status: ResponseStatus = Field(description="Response status")
	message: str = Field(description="Response message")
	error: dict[str, str] | None = Field(None, description="Error details")


class RecordingUploadResponse(BaseUploadResponse):
	"""Recording upload service response."""

	data: RecordingUploadData = Field(description="Recording upload data")


class TranscriptUploadResponse(BaseUploadResponse):
	"""Transcript upload service response."""

	data: TranscriptUploadData = Field(description="Transcript upload data")


class RecordingUploadRequest(BaseSchema):
	"""Recording upload request data."""

	call_sid: str = Field(alias="callSid", description="Call session identifier")
	duration: str = Field(description="Recording duration")


class TranscriptUploadRequest(BaseSchema):
	"""Transcript upload request."""

	call_sid: str = Field(alias="callSid", description="Call session identifier")
