import asyncio
from pathlib import Path
from typing import ClassVar, override

import aiohttp
from pipecat.services.piper.tts import PiperTTSService
from pipecat.utils.text.markdown_text_filter import MarkdownTextFilter

from vox_signal.adapter.repository import TTSRepository
from vox_signal.core.config import settings
from vox_signal.core.utils import logger


class PiperTextToSpeechAdapter(TTSRepository):
	"""
	Adapter for Piper TTS service with shared session management.

	Uses a class-level aiohttp.ClientSession that is reused across all TTS
	calls to avoid creating new sessions per request (which would leak memory).
	"""

	_session: ClassVar[aiohttp.ClientSession | None] = None
	_lock: ClassVar[asyncio.Lock] = asyncio.Lock()

	@classmethod
	async def _get_session(cls) -> aiohttp.ClientSession:
		"""Get or create the shared aiohttp session."""
		async with cls._lock:
			if cls._session is None or cls._session.closed:
				cls._session = aiohttp.ClientSession()
				logger.info("Created new aiohttp session for TTS")
			return cls._session

	@classmethod
	async def close_session(cls) -> None:
		"""
		Close the shared aiohttp session.

		Call this during application shutdown to ensure proper cleanup.
		"""
		async with cls._lock:
			if cls._session is not None and not cls._session.closed:
				await cls._session.close()
				cls._session = None
				logger.info("Closed aiohttp session for TTS")

	@override
	@staticmethod
	async def setup(
		voice: str = "en_US-lessac-high",
		speed: float = 1.0,
	) -> PiperTTSService:
		session = await PiperTextToSpeechAdapter._get_session()

		return PiperTTSService(
			base_url=settings.bot.PIPER_BASE_URL,
			download_dir=Path("store"),
			aiohttp_session=session,
			text_filters=[MarkdownTextFilter()],
			voice_id=voice,
			speed=speed,
		)
