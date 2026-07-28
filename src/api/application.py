"""
FastAPI application factory and configuration.

This module creates and configures the FastAPI application with:
- CORS middleware for cross-origin requests
- Trace ID middleware for request correlation
- Logging middleware for request/response logging
- Feature routers for API endpoints
"""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.openapi.models import Server
from fastapi.responses import HTMLResponse, ORJSONResponse
from scalar_fastapi import (
	get_scalar_api_reference,  # pyright: ignore [reportUnknownVariableType]
)
from starlette.middleware.cors import CORSMiddleware

from vox_signal.api.handlers import register_exception_handlers
from vox_signal.api.lifespan import lifespan
from vox_signal.core.config import settings
from vox_signal.core.middlewares import LoggingMiddleware, TraceIDMiddleware, get_trace_id
from vox_signal.features import api
from vox_signal.schema.response import APIResponse, ResponseUtils

DEMO_HTML_PATH = Path(__file__).resolve().parents[2] / "templates" / "index.html"


def create_app() -> FastAPI:
	"""
	Create a FastAPI application instance with the '/api' base path.

	Middleware order (executed in reverse order of registration):
	1. TraceIDMiddleware - Generates trace ID (runs first)
	2. LoggingMiddleware - Logs requests with trace ID
	3. CORSMiddleware - Handles CORS

	Returns:
		FastAPI: The configured application instance.

	"""
	_app = FastAPI(
		debug=settings.app.DEBUG,
		lifespan=lifespan,
		title=settings.app.TITLE,
		description=settings.app.DESCRIPTION,
		summary=settings.app.SUMMARY,
		default_response_class=ORJSONResponse,
		openapi_url="/api/openapi.json",
		servers=[
			Server(
				url="http://0.0.0.0:8000",
				description="Local server",
			).model_dump(),
			Server(
				url="https://signal.voxloom.in",
				description="VoxSignal Server",
			).model_dump(),
		],
	)

	# Middleware is executed in reverse order of registration
	# So we register: CORS -> Logging -> TraceID
	# Which executes as: TraceID -> Logging -> CORS

	_app.add_middleware(
		CORSMiddleware,
		allow_origins=["*"],
		allow_credentials=True,
		allow_methods=["*"],
		allow_headers=["*"],
	)

	# Logging middleware - logs requests/responses with trace ID
	_app.add_middleware(LoggingMiddleware)

	# Trace ID middleware - generates/propagates trace IDs (runs first)
	_app.add_middleware(TraceIDMiddleware)

	_app.include_router(router=api)

	# Register exception handlers for standardized error responses
	register_exception_handlers(_app)

	return _app


# Create the application instance
app: FastAPI = create_app()


@app.get("/", include_in_schema=False)
async def root() -> HTMLResponse:
	"""
	Root endpoint that serves the demo HTML page.

	Returns:
		HTMLResponse containing the demo page.

	"""
	html_content = DEMO_HTML_PATH.read_text()
	return HTMLResponse(content=html_content, status_code=200)


@app.get(
	"/health",
	name="health",
	tags=["Health"],
	description="Check the health of the application.",
)
async def health() -> APIResponse:
	"""
	Check the health of the application.

	Returns:
		A JSON response with status, version, and trace ID.

	"""
	return ResponseUtils.success(
		message=f"{settings.app.TITLE} API is healthy",
		data={
			"version": settings.app.VERSION,
			"traceId": get_trace_id(),
		},
	)


@app.get("/scalar", include_in_schema=False)
async def scalar_html() -> HTMLResponse:
	"""Serve Scalar API documentation."""
	return get_scalar_api_reference(
		title=settings.app.TITLE,
		dark_mode=True,
		openapi_url=app.openapi_url,  # type: ignore
		scalar_proxy_url="https://proxy.scalar.com",
	)


@app.post("/connect")
async def bot_connect(_: Request) -> dict[str, str]:
	"""Get WebSocket connection URL for bot."""
	ws_url = "ws://localhost:8000/api/socket/ws"
	return {"ws_url": ws_url}
