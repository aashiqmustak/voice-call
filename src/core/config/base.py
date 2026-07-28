import binascii
import logging
import os
from functools import lru_cache
from typing import Annotated, ClassVar, Self

from granian.log import LogLevels
from pydantic import AfterValidator, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

TRUE_VALUES = {"true", "1", "yes", "y", "t"}

GRANIAN_LOG_MAPPING = {
	"INFO": LogLevels.info,
	"DEBUG": LogLevels.debug,
	"WARNING": LogLevels.warning,
	"ERROR": LogLevels.error,
	"CRITICAL": LogLevels.critical,
}


def allowed_origins_validator(v: list[str] | None) -> list[str]:
	if not v:
		return ["*"]
	if isinstance(v, str):
		return [origin.strip() for origin in v.split(",")]
	return v


def true_bool_validator(v: str | bool) -> bool:
	if isinstance(v, bool):
		return v
	return v.lower() in TRUE_VALUES


def secret_key_validator(v: str | None) -> str:
	if v:
		return v
	return binascii.hexlify(os.urandom(32)).decode()


class LogSettings(BaseSettings):
	LEVEL: int = logging.INFO
	GRANIAN_ACCESS_LEVEL: int = 30
	GRANIAN_ERROR_LEVEL: int = 20
	GRANIAN_LOG_LEVEL: LogLevels = LogLevels.info

	@model_validator(mode="after")
	def granian_log_level(self) -> Self:
		if not self.GRANIAN_LOG_LEVEL:
			level_name = logging.getLevelName(self.LEVEL)
			self.GRANIAN_LOG_LEVEL = GRANIAN_LOG_MAPPING.get(  # pyright: ignore[reportConstantRedefinition]
				level_name,
				LogLevels.info,
			)
		return self

	model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
		env_prefix="VOX_SIGNAL_LOG_",
	)


class AppSettings(BaseSettings):
	"""
	Application settings.
	"""

	DEBUG: Annotated[
		bool,
		AfterValidator(true_bool_validator),
	] = False
	VERSION: str = "1.0.0"
	TITLE: str = "Vox Signal Server"
	SUMMARY: str = "Vox Signal: AI-powered communications orchestrator"
	DESCRIPTION: str = "Vox Signal API provides backend services for integrating AI services for voice processing, including STT, LLM, and TTS."
	ALLOWED_CORS_ORIGINS: Annotated[
		list[str] | str | None,
		AfterValidator(allowed_origins_validator),
	] = None
	SECRET_KEY: Annotated[str | None, AfterValidator(secret_key_validator)] = None
	JWT_ENCRYPTION_ALGORITHM: str = "HS256"

	model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
		extra="ignore",
		env_file=".env",
		env_prefix="VOX_SIGNAL_APP_",
		env_file_encoding="utf-8",
	)


class ServerSettings(BaseSettings):
	HOST: str = "0.0.0.0"
	PORT: int = 8000
	APP_LOCATION: str = "src.vox_signal.api.application:app"
	HTTP_WORKERS: int = 1

	model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
		extra="ignore",
		env_file=".env",
		env_prefix="VOX_SIGNAL_SERVER_",
		env_file_encoding="utf-8",
	)


class BotSettings(BaseSettings):
	OLLAMA_BASE_URL: str = "http://localhost:11434/v1"
	PIPER_BASE_URL: str = "http://localhost:5000"
	OPENROUTER_API_KEY: str = ""
	OLLAMA_API_KEY: str = ""

	model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
		extra="ignore",
		env_file=".env",
		env_prefix="VOX_SIGNAL_BOT_",
		env_file_encoding="utf-8",
	)


class TwilioSettings(BaseSettings):
	ACCOUNT_SID: str = ""
	AUTH_TOKEN: str = ""
	model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
		extra="ignore",
		env_file=".env",
		env_prefix="VOX_SIGNAL_TWILIO_",
		env_file_encoding="utf-8",
	)


class PlivoSettings(BaseSettings):
	AUTH_ID: str = ""
	AUTH_TOKEN: str = ""
	model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
		extra="ignore",
		env_file=".env",
		env_prefix="VOX_SIGNAL_PLIVO_",
		env_file_encoding="utf-8",
	)


class ExternalServicesSettings(BaseSettings):
	UPLOADER_BASE_URL: str = "http://localhost:3000"
	DATA_VAULT_BASE_URL: str = "http://localhost:4000"

	@model_validator(mode="after")
	def validate_urls(self) -> Self:
		"""Validate that service URLs are properly formatted."""
		for url_attr in ["UPLOADER_BASE_URL", "DATA_VAULT_BASE_URL"]:
			url: str = getattr(self, url_attr)
			if url and not url.startswith(("http://", "https://")):
				raise ValueError(f"{url_attr} must start with http:// or https://")
		return self

	model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
		extra="ignore",
		env_file=".env",
		env_prefix="VOX_SERVICES_",
		env_file_encoding="utf-8",
	)


class HttpSettings(BaseSettings):
	"""HTTP client configuration for connection pooling and timeouts."""

	# Connection pool settings
	MAX_CONNECTIONS: int = 100
	MAX_KEEPALIVE_CONNECTIONS: int = 20
	KEEPALIVE_EXPIRY: float = 30.0

	# Timeout settings (in seconds)
	CONNECT_TIMEOUT: float = 5.0
	READ_TIMEOUT: float = 30.0
	WRITE_TIMEOUT: float = 30.0
	POOL_TIMEOUT: float = 10.0

	# Retry settings
	MAX_RETRIES: int = 3
	RETRY_BACKOFF_BASE: float = 0.5

	model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
		extra="ignore",
		env_file=".env",
		env_prefix="VOX_HTTP_",
		env_file_encoding="utf-8",
	)


class Settings(BaseSettings):
	app: AppSettings = Field(default_factory=AppSettings)
	server: ServerSettings = Field(default_factory=ServerSettings)
	log: LogSettings = Field(default_factory=LogSettings)
	bot: BotSettings = Field(default_factory=BotSettings)
	twilio: TwilioSettings = Field(default_factory=TwilioSettings)
	services: ExternalServicesSettings = Field(default_factory=ExternalServicesSettings)
	plivo: PlivoSettings = Field(default_factory=PlivoSettings)
	http: HttpSettings = Field(default_factory=HttpSettings)


@lru_cache
def get_settings() -> Settings:
	"""
	Get the application settings, cached for performance.

	Returns:
			Settings: The application settings instance.

	"""
	return Settings()


settings = get_settings()
