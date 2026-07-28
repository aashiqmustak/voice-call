from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from vox_signal.adapter.adapters.tts_adapter import PiperTextToSpeechAdapter
from vox_signal.core.http import HttpClientManager
from vox_signal.core.utils import logger


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
	"""Application lifespan manager with resource initialization and cleanup."""
	logger.info(f"Starting application: {app.title}")

	# Startup: Initialize shared resources
	await HttpClientManager.startup()

	yield

	# Shutdown: Cleanup shared resources
	await HttpClientManager.shutdown()
	await PiperTextToSpeechAdapter.close_session()
	logger.info("Application shutdown complete")
