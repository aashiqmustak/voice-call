import asyncio
from typing import ClassVar

import httpx

from vox_signal.core.config import settings
from vox_signal.core.utils import logger


class HttpClientError(Exception):
	"""HTTP client error raised when client operations fail."""


class HttpClientManager:
	"""
	Centralized HTTP client manager with connection pooling and lifecycle management.

	This class provides a singleton httpx.AsyncClient that is shared across all services,
	enabling connection pooling and consistent timeout configuration.

	Usage:
		# In application lifespan:
		await HttpClientManager.startup()

	Yield:
		await HttpClientManager.shutdown()

		# In services:
		client = HttpClientManager.get_client()
		response = await client.get("/endpoint")

	"""

	_instance: ClassVar[httpx.AsyncClient | None] = None
	_lock: ClassVar[asyncio.Lock] = asyncio.Lock()

	@classmethod
	async def startup(cls) -> None:
		"""
		Initialize the shared HTTP client.

		Call this during application startup. Configures connection pooling,
		timeouts, and HTTP/2 support based on application settings.
		"""
		async with cls._lock:
			if cls._instance is not None:
				logger.warning("HTTP client already initialized")
				return

			http_config = settings.http

			timeout = httpx.Timeout(
				connect=http_config.CONNECT_TIMEOUT,
				read=http_config.READ_TIMEOUT,
				write=http_config.WRITE_TIMEOUT,
				pool=http_config.POOL_TIMEOUT,
			)

			limits = httpx.Limits(
				max_connections=http_config.MAX_CONNECTIONS,
				max_keepalive_connections=http_config.MAX_KEEPALIVE_CONNECTIONS,
				keepalive_expiry=http_config.KEEPALIVE_EXPIRY,
			)

			cls._instance = httpx.AsyncClient(
				timeout=timeout,
				limits=limits,
				http2=True,
			)

			logger.info(
				"HTTP client initialized",
				max_connections=http_config.MAX_CONNECTIONS,
				connect_timeout=http_config.CONNECT_TIMEOUT,
				read_timeout=http_config.READ_TIMEOUT,
			)

	@classmethod
	async def shutdown(cls) -> None:
		"""
		Close the HTTP client and release all connections.

		Call this during application shutdown to ensure graceful cleanup.
		"""
		async with cls._lock:
			if cls._instance is not None:
				await cls._instance.aclose()
				cls._instance = None
				logger.info("HTTP client closed")

	@classmethod
	def get_client(cls) -> httpx.AsyncClient:
		"""
		Get the shared HTTP client instance.

		Raises:
			HttpClientError: If the client has not been initialized via startup().

		Returns:
			The shared httpx.AsyncClient instance.

		"""
		if cls._instance is None:
			raise HttpClientError(
				"HTTP client not initialized. Call HttpClientManager.startup() first.",
			)
		return cls._instance

	@classmethod
	def is_initialized(cls) -> bool:
		"""Check if the HTTP client has been initialized."""
		return cls._instance is not None
