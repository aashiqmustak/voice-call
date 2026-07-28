# pyright: reportUnusedFunction=false

import datetime
import io
from typing import final

import httpx

from vox_signal.adapter.tools.schema import (
	TranscriptUploadRequest,
	TranscriptUploadResponse,
)
from vox_signal.core.config import settings
from vox_signal.core.constants import TIMESTAMP_FORMAT
from vox_signal.core.http.http import HttpXClient
from vox_signal.core.utils import logger


@final
class TranscriptHandler:
	"""
	Production-grade handler for real-time transcript updates.

	Responsibilities:
	- Receive transcript updates from Pipecat context aggregators
	- Maintain an in-memory transcript state for the duration of a call

	This class is intentionally NOT an LLM tool.
	"""

	def __init__(self) -> None:
		self._transcripts: list[dict[str, str]] = []
		logger.debug("TranscriptHandler initialized")

	@property
	def transcripts(self) -> list[dict[str, str]]:
		"""Return all captured transcript messages."""
		return self._transcripts

	def clear(self) -> None:
		"""Clear transcript state (typically on call end)."""
		self._transcripts.clear()
		logger.debug("Transcript state cleared")

	async def handle_transcript(self, role: str, content: str) -> None:
		"""Handle a new transcript message from the aggregators."""
		timestamp = datetime.datetime.now(datetime.UTC).strftime(TIMESTAMP_FORMAT)
		self._transcripts.append(
			{
				"role": role,
				"content": content,
				"timestamp": timestamp,
			},
		)
		logger.info(
			"Transcript message captured",
			role=role,
			content=content,
		)
		logger.info(
			"Transcript message captured",
			role=role,
			content=content[:100] + "..." if len(content) > 100 else content,
		)

	def transcript(self) -> str:
		"""Return formatted transcript for logging."""
		return "\n".join(
			f"{msg['timestamp']}: {msg['role'].upper()}: {msg['content'].strip()}"
			for msg in self.transcripts
			if msg.get("content", "").strip()
		)

	async def upload(self, sid: str) -> TranscriptUploadResponse | None:
		"""Upload the current transcript as a temp txt file."""
		transcript_text = self.transcript()

		content = transcript_text or "No transcript available."

		timestamp = datetime.datetime.now(datetime.UTC).strftime(TIMESTAMP_FORMAT)
		filename = f"transcript_{sid}_{timestamp}.txt"
		transcript_io: io.BytesIO | None = None
		try:
			transcript_io = io.BytesIO(content.encode("utf-8"))

			request_data = TranscriptUploadRequest(callSid=sid)

			client = HttpXClient(settings.services.UPLOADER_BASE_URL)
			response = await client.post(
				vox_upload_endpoint="/transcript/upload",
				files={
					"file": (
						filename,
						transcript_io,
						"text/plain",
					),
				},
				data=request_data.model_dump(by_alias=True),
			)

			response_data = TranscriptUploadResponse.model_validate_json(response.text)
			logger.info("Transcript upload response", json=response_data.model_dump())

			logger.info(
				"Transcript uploaded successfully",
				filename=filename,
				size_bytes=len(content),
			)

			return response_data

		except httpx.HTTPError as upload_error:
			logger.error(
				"Transcript upload failed",
				filename=filename,
				error=str(upload_error),
			)
			return None
		finally:
			if transcript_io:
				transcript_io.close()
