from typing import TYPE_CHECKING

import httpx
from tenacity import (
	RetryCallState,
	retry,
	retry_if_exception_type,
	stop_after_attempt,
	wait_exponential,
)

from vox_signal.core.config import settings
from vox_signal.core.utils import logger

if TYPE_CHECKING:
	from collections.abc import Callable


def _log_retry(retry_state: RetryCallState) -> None:
	"""Log retry attempts for debugging."""
	logger.warning(
		"Retrying HTTP request",
		attempt=retry_state.attempt_number,
		exception=str(retry_state.outcome.exception()) if retry_state.outcome else None,
	)


def retry_on_transient_error[F: Callable[..., object]](func: F) -> F:
	"""
	Decorator that retries HTTP requests on transient errors.

	Retries on:
	- httpx.TimeoutException: Connection or read timeouts
	- httpx.NetworkError: Network connectivity issues

	Uses exponential backoff with configurable settings from HttpSettings.

	Example:
		@retry_on_transient_error
		async def fetch_data():
			client = HttpClientManager.get_client()
			return await client.get("/api/data")

	"""
	http_config = settings.http

	decorated: F = retry(
		retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
		stop=stop_after_attempt(http_config.MAX_RETRIES),
		wait=wait_exponential(
			multiplier=http_config.RETRY_BACKOFF_BASE,
			min=0.5,
			max=10,
		),
		before_sleep=_log_retry,
		reraise=True,
	)(func)

	return decorated
