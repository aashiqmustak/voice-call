from abc import ABC, abstractmethod

from pipecat.services.piper.tts import PiperTTSService


class TTSRepository(ABC):
	@staticmethod
	@abstractmethod
	async def setup() -> PiperTTSService:
		pass
