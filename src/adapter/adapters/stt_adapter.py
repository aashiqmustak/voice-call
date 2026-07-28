from typing import override

from pipecat.services.whisper.stt import Model, WhisperSTTService

from vox_signal.adapter.repository import STTRepository


class WhisperSTTAdapter(STTRepository):
	@override
	@staticmethod
	async def setup(model: Model = Model.TINY) -> WhisperSTTService:
		return WhisperSTTService(
			model=model,
			device="cpu",
		)
