from typing import override

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from vox_signal.core.utils import end_stage_logger, stage_logger


class LoggingMiddleware(BaseHTTPMiddleware):
	"""
	HTTP request/response logging middleware.

	Logs:
	- Request start: client info, method, path, HTTP version
	- Request end: same info + response status code

	Trace ID is automatically included in logs via the structlog processor.
	"""

	def __init__(self, app: ASGIApp) -> None:
		super().__init__(app)

	@override
	async def dispatch(
		self,
		request: Request,
		call_next: RequestResponseEndpoint,
	) -> Response:
		# Extract client info
		client_host = request.client.host if request.client else "unknown"
		client_port = request.client.port if request.client else 0
		method = request.method
		path = request.url.path
		http_version: str = request.scope.get("http_version", "1.1")

		# Log request start
		stage_logger.info(
			"Request started",
			client=f"{client_host}:{client_port}",
			method=method,
			path=path,
			http_version=http_version,
		)

		# Process request
		response = await call_next(request)

		# Log request end
		end_stage_logger.info(
			"Request completed",
			client=f"{client_host}:{client_port}",
			method=method,
			path=path,
			http_version=http_version,
			status_code=response.status_code,
		)

		return response
