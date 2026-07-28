from datetime import datetime
from enum import StrEnum
from typing import ClassVar, Literal

import httpx
from pydantic import BaseModel

from vox_signal.core.config.base import settings
from vox_signal.core.http import HttpClientManager, retry_on_transient_error
from vox_signal.core.logging import audit_logger
from vox_signal.core.logging.events import AuditEventTypes
from vox_signal.core.utils import logger
from vox_signal.exceptions import CallServiceException
from vox_signal.schema.base import BaseSchema
from vox_signal.schema.shared import SurrealRecord

HttpMethod = Literal["POST", "PUT"]


class CallOutcome(StrEnum):
	voicemail = "voicemail"
	human_hangup = "human-hangup"
	ai_hangup = "ai-hangup"
	error = "error"


class UpdateCallSession(BaseSchema):
	call_sid: str
	call_outcome: CallOutcome | None = None
	ended_by: str | None = None
	stt_tokens_spent: int | None = None
	input_llm_tokens: int | None = None
	output_llm_tokens: int | None = None
	tts_tokens_spent: int | None = None


class WebRTCFinalSession(BaseSchema):
	call_sid: str
	agent_id: SurrealRecord
	started_at: datetime | None = None
	answered_at: datetime | None = None
	ended_at: datetime | None = None
	duration_seconds: float | None = None
	billable_seconds: float | None = None
	ended_by: str | None = None
	call_outcome: CallOutcome | None
	error_code: str | None = None
	error_message: str | None = None
	stt_tokens_spent: int | None = None
	input_llm_tokens: int | None = None
	output_llm_tokens: int | None = None
	tts_tokens_spent: int | None = None


class CallService:
	"""HTTP client for managing call session lifecycle."""

	_DEFAULT_HEADERS: ClassVar[dict[str, str]] = {
		"Content-Type": "application/json",
		"Accept": "application/json",
	}

	def __init__(self) -> None:
		self._base_url: str = settings.services.DATA_VAULT_BASE_URL.rstrip("/")

	@retry_on_transient_error
	async def _request(
		self,
		method: HttpMethod,
		path: str,
		payload: BaseModel,
		call_sid: str | None = None,
	) -> None:
		"""Make an HTTP request to data-vault."""
		client = HttpClientManager.get_client()
		data = payload.model_dump(exclude_none=True, by_alias=True, mode="json")
		url = f"{self._base_url}{path}"

		try:
			response = await client.request(method, url, json=data, headers=self._DEFAULT_HEADERS)
			_ = response.raise_for_status()

		except httpx.TimeoutException as exc:
			logger.error("Timeout in call service", method=method, path=path, call_sid=call_sid)
			raise CallServiceException(
				message=f"Timeout during {method} {path}",
				call_sid=call_sid,
			) from exc

		except httpx.HTTPStatusError as exc:
			status_code = exc.response.status_code
			logger.error(
				"HTTP error from call service",
				method=method,
				path=path,
				status_code=status_code,
			)
			if status_code == 404:
				raise CallServiceException.not_found(call_sid or "unknown") from exc
			raise CallServiceException(
				message=f"HTTP {status_code} from {method} {path}",
				call_sid=call_sid,
			) from exc

		except httpx.RequestError as exc:
			logger.error("Request error in call service", method=method, path=path, error=str(exc))
			raise CallServiceException(
				message=f"Connection error: {exc}",
				call_sid=call_sid,
			) from exc

	async def update(self, data: UpdateCallSession) -> None:
		"""Update call session with token usage (Twilio/Plivo calls)."""
		await self._request("PUT", f"/call/{data.call_sid}", data, call_sid=data.call_sid)
		audit_logger.call_event(
			AuditEventTypes.CALL_ENDED,
			data.call_sid,
			success=True,
			agent_id=None,
			metadata={
				"outcome": data.call_outcome or None,
				"ended_by": data.ended_by,
			},
		)

	async def create_webrtc(self, data: WebRTCFinalSession) -> None:
		"""Create finalized WebRTC call session (called at end of WebRTC call)."""
		await self._request("POST", "/call/create", data, call_sid=data.call_sid)
		audit_logger.call_event(
			AuditEventTypes.CALL_ENDED,
			data.call_sid,
			success=True,
			agent_id=str(data.agent_id),
			metadata={
				"ended_by": data.ended_by,
			},
		)
