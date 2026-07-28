from abc import ABC, abstractmethod

from pipecat.services.whisper.stt import Model, WhisperSTTService


class STTRepository(ABC):
	@staticmethod
	@abstractmethod
	async def setup(model: Model) -> WhisperSTTService:
		pass
