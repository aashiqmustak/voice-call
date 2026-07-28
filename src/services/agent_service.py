import httpx

from vox_signal.core.config import settings
from vox_signal.core.http import HttpClientManager, retry_on_transient_error
from vox_signal.core.logging import audit_logger
from vox_signal.core.utils import logger
from vox_signal.exceptions import AgentServiceException, ConfigException
from vox_signal.schema import SurrealRecord
from vox_signal.schema.base import BaseSchema


class AgentPrivacyConfig(BaseSchema):
	record: bool
	recordRetentionDays: int


class AgentBehaviorConfig(BaseSchema):
	eager: str
	takeTurnAfterSeconds: float
	endAfterSilentSeconds: int
	maxDuration: int


class LLMVoiceConfig(BaseSchema):
	name: str


class VoiceConfig(BaseSchema):
	model: LLMVoiceConfig
	speed: float | int


class RuntimeAgentConfig(BaseSchema):
	id: SurrealRecord
	name: str
	behavior: AgentBehaviorConfig
	privacy: AgentPrivacyConfig
	llm: LLMVoiceConfig
	voice: VoiceConfig
	prompt: str
	greetings: str


class AgentResponse(BaseSchema):
	"""Response from data-vault agent endpoint."""

	data: RuntimeAgentConfig
	message: str
	status: str


class AgentService:
	@staticmethod
	@retry_on_transient_error
	async def get(agent_id: str, call_sid: str | None = None) -> RuntimeAgentConfig:
		"""Fetch agent configuration from Data-Vault."""
		base_url = settings.services.DATA_VAULT_BASE_URL
		if not base_url:
			raise ConfigException(message="DATA_VAULT_BASE_URL not configured")

		url = f"{base_url.rstrip('/')}/agents/{agent_id}"
		logger.info("Fetching agent", agent_id=agent_id, call_sid=call_sid)

		try:
			client = HttpClientManager.get_client()
			resp = await client.get(url)
			_ = resp.raise_for_status()

			agent_resp = AgentResponse.model_validate_json(resp.text)

			audit_logger.log(
				"agent.fetch_success",
				success=True,
				agent_id=agent_id,
				call_sid=call_sid,
			)
			return agent_resp.data

		except httpx.TimeoutException as exc:
			logger.error("Timeout fetching agent", agent_id=agent_id, error=str(exc))
			audit_logger.log(
				"agent.fetch_failed",
				success=False,
				agent_id=agent_id,
				call_sid=call_sid,
				metadata={"error_code": "AGENT_FETCH_TIMEOUT", "message": str(exc)},
			)
			raise AgentServiceException.fetch_timeout(agent_id) from exc

		except httpx.HTTPStatusError as exc:
			status_code = exc.response.status_code
			logger.error("HTTP error fetching agent", agent_id=agent_id, status_code=status_code)
			audit_logger.log(
				"agent.fetch_failed",
				success=False,
				agent_id=agent_id,
				call_sid=call_sid,
				metadata={"error_code": "AGENT_FETCH_FAILED", "http_status": status_code},
			)
			if status_code == 404:
				raise AgentServiceException.not_found(agent_id) from exc
			raise AgentServiceException.fetch_failed(
				agent_id,
				reason=f"HTTP {status_code}",
			) from exc

		except httpx.RequestError as exc:
			logger.error("Request error fetching agent", agent_id=agent_id, error=str(exc))
			audit_logger.log(
				"agent.fetch_failed",
				success=False,
				agent_id=agent_id,
				call_sid=call_sid,
				metadata={"error_code": "AGENT_FETCH_FAILED", "message": str(exc)},
			)
			raise AgentServiceException.fetch_failed(agent_id, reason=str(exc)) from exc
