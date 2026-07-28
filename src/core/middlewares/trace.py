"""
Trace ID middleware for request correlation.

This module provides:
- TraceIDMiddleware: Generates unique trace IDs for each request
- get_trace_id(): Function to retrieve current trace ID
- Automatic injection into structlog context

The trace ID is:
1. Generated at the start of each request (or extracted from X-Trace-ID header)
2. Stored in contextvars for access throughout the request lifecycle
3. Injected into all log entries via structlog
4. Added to response headers as X-Trace-ID
5. Available for inclusion in error responses
"""

import uuid
from contextvars import ContextVar
from typing import override

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

# Context variable to store the trace ID for the current request
_trace_id_ctx: ContextVar[str | None] = ContextVar("trace_id", default=None)

# Header name for trace ID
TRACE_ID_HEADER = "X-Trace-ID"


def generate_trace_id() -> str:
	"""
	Generate a unique trace ID.

	Format: vox-{random_hex}
	Example: vox-a1b2c3d4

	Returns:
		A unique trace ID string

	"""
	# Use UUID4 for uniqueness, take first 8 chars for brevity
	unique_part = uuid.uuid4().hex[:8]
	# Add a prefix for easy identification in logs
	return f"vox-{unique_part}"


def get_trace_id() -> str | None:
	"""
	Get the current request's trace ID.

	Returns:
		The trace ID for the current request, or None if not in a request context

	Usage:
		from vox_signal.core.middlewares.trace import get_trace_id

		trace_id = get_trace_id()
		logger.info("Processing request", trace_id=trace_id)

	"""
	return _trace_id_ctx.get()


def set_trace_id(trace_id: str) -> None:
	"""
	Set the trace ID for the current context.

	This is primarily used by the middleware, but can be used
	for testing or background tasks.

	Args:
		trace_id: The trace ID to set

	"""
	_trace_id_ctx.set(trace_id)


def clear_trace_id() -> None:
	"""
	Clear the trace ID from the current context.

	Called at the end of request processing.
	"""
	_trace_id_ctx.set(None)


class TraceIDMiddleware(BaseHTTPMiddleware):
	"""
	Middleware that generates and propagates trace IDs.

	For each request:
	1. Checks for existing X-Trace-ID header (for distributed tracing)
	2. Generates a new trace ID if not present
	3. Stores in contextvars for access during request processing
	4. Adds X-Trace-ID to response headers

	Usage:
		from fastapi import FastAPI
		from vox_signal.core.middlewares.trace import TraceIDMiddleware

		app = FastAPI()
		app.add_middleware(TraceIDMiddleware)

	"""

	def __init__(self, app: ASGIApp) -> None:
		super().__init__(app)

	@override
	async def dispatch(
		self,
		request: Request,
		call_next: RequestResponseEndpoint,
	) -> Response:
		# Check for incoming trace ID header (distributed tracing)
		trace_id = request.headers.get(TRACE_ID_HEADER)

		# Generate new trace ID if not provided
		if not trace_id:
			trace_id = generate_trace_id()

		# Store in context for access during request
		set_trace_id(trace_id)

		try:
			# Process the request
			response = await call_next(request)

			# Add trace ID to response headers
			response.headers[TRACE_ID_HEADER] = trace_id

			return response
		finally:
			# Clean up context
			clear_trace_id()
