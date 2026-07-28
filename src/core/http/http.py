from collections.abc import Mapping, Sequence
from typing import IO, Any

import httpx

from vox_signal.core.http import HttpClientManager
from vox_signal.core.utils import logger

RequestData = Mapping[str, Any]

FileContent = IO[bytes] | bytes | str
FileTypes = (
	FileContent
	| tuple[str | None, FileContent]
	| tuple[str | None, FileContent, str | None]
	| tuple[str | None, FileContent, str | None, Mapping[str, str]]
)

RequestFiles = Mapping[str, FileTypes] | Sequence[tuple[str, FileTypes]]


class HttpXClient:
	"""
	Minimal async HTTP client wrapper using shared connection pool.

	Uses the centralized HttpClientManager for connection pooling. No longer
	manages its own client lifecycle - cleanup is handled by application lifespan.

	Usage:
		client = HttpXClient(base_url)
		response = await client.post("/endpoint", data=...)
	"""

	def __init__(self, base_url: str) -> None:
		self._base_url: str = base_url.rstrip("/")

	async def post(
		self,
		vox_upload_endpoint: str,
		*,
		data: RequestData | None = None,
		json: Mapping[str, str] | None = None,
		files: RequestFiles | None = None,
		headers: Mapping[str, str] | None = None,
	) -> httpx.Response:
		client = HttpClientManager.get_client()
		url = f"{self._base_url}{vox_upload_endpoint}"

		try:
			response = await client.post(
				url,
				data=data,
				files=files,
				json=json,
				headers=headers,
			)
			response.raise_for_status()
			return response
		except httpx.HTTPError as http_error:
			logger.error(f"HTTP Error: {http_error}")
			raise
