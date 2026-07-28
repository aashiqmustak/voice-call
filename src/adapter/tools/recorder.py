# pyright: reportImportCycles=false
import datetime
import io
import wave
from typing import TYPE_CHECKING

from pipecat.processors.audio.audio_buffer_processor import AudioBufferProcessor

from vox_signal.adapter.tools.schema import (
	RecordingUploadRequest,
	RecordingUploadResponse,
)
from vox_signal.core.config import settings
from vox_signal.core.http.http import HttpXClient
from vox_signal.core.logging import audit_logger
from vox_signal.core.logging.events import AuditEventTypes
from vox_signal.core.utils import logger
from vox_signal.schema.shared import SurrealRecord  # noqa: TC001

if TYPE_CHECKING:
	from vox_signal.adapter.session import TransportConfig

DEFAULT_SAMPLE_RATE = 16000
DEFAULT_AUDIO_FORMAT = "wav"
DEFAULT_NUM_CHANNELS = 1
TIMESTAMP_FORMAT = "%Y%m%d_%H%M%S"
SAMPLE_WIDTH = 2  # 16-bit audio


class Recorder:
	"""Adapter for recording conversations using Pipecat's AudioBufferProcessor."""

	sample_rate: int
	audio_format: str
	num_channels: int
	_processor: AudioBufferProcessor | None

	def __init__(
		self,
		sample_rate: int = DEFAULT_SAMPLE_RATE,
		audio_format: str = DEFAULT_AUDIO_FORMAT,
		num_channels: int = DEFAULT_NUM_CHANNELS,
	) -> None:
		"""
		Initialize the recording adapter.

		Args:
			sample_rate: Audio sample rate (default: 16000 Hz)
			audio_format: Audio format (default: "wav")
			num_channels: 1 for mono, 2 for stereo (user left, bot right)

		"""
		self.sample_rate = sample_rate
		self.audio_format = audio_format
		self.num_channels = num_channels
		self._processor = None
		self.recording_id: SurrealRecord | None = None

	async def _upload_recording(
		self,
		audio: bytes,
		call_sid: str,
		recording_id: str,
		sample_rate: int,
		num_channels: int,
	) -> RecordingUploadResponse:
		"""
		Upload audio recording to cloud storage.

		Args:
			audio: Raw audio data bytes
			call_sid: Session identifier
			recording_id: Unique recording identifier
			sample_rate: Audio sample rate
			num_channels: Number of audio channels

		Returns:
			RecordingUploadResponse: Upload service response

		"""
		audio_io = io.BytesIO()

		with wave.open(audio_io, "wb") as wf:
			wf.setnchannels(num_channels)
			wf.setsampwidth(SAMPLE_WIDTH)
			wf.setframerate(sample_rate)
			wf.writeframes(audio)

		audio_io.seek(0)

		# Calculate actual duration in seconds
		duration = len(audio) / (sample_rate * num_channels * SAMPLE_WIDTH)

		# Create request data using Pydantic model
		request_data = RecordingUploadRequest(
			callSid=call_sid,
			duration=str(duration),
		)

		http = HttpXClient(settings.services.UPLOADER_BASE_URL)
		response = await http.post(
			vox_upload_endpoint="/recording/upload",
			data=request_data.model_dump(by_alias=True),
			files={
				"file": (
					f"{recording_id}.wav",
					audio_io,
					"audio/wav",
				),
			},
		)

		# Parse response using Pydantic model
		response_data = RecordingUploadResponse.model_validate_json(response.text)
		logger.info("Recording upload response", json=response_data.model_dump())

		# Store the recording_id from the API response
		if response_data.status == "success":
			self.recording_id = response_data.data.id
			logger.info("Recording ID captured", recording_id=self.recording_id)

			# Log successful recording upload
			audit_logger.recording_event(
				AuditEventTypes.RECORDING_UPLOADED,
				call_sid,
				success=True,
				recording_id=str(self.recording_id),
				metadata={"duration_seconds": duration, "file_size_bytes": len(audio)},
			)

		return response_data

	def create_processor(self, call_sid: str) -> AudioBufferProcessor:
		# recording_id is assigned in _upload_recording after a successful upload
		audio_buffer = AudioBufferProcessor(
			sample_rate=self.sample_rate,
			num_channels=self.num_channels,
		)

		@audio_buffer.event_handler("on_audio_data")
		async def on_audio_data(  # pyright: ignore[reportUnusedFunction]
			_buffer: bytes,
			audio: bytes,
			sample_rate: int,
			num_channels: int,
		) -> None:
			try:
				# Generate temporary recording ID for upload
				recording_identifier = (
					f"rec_{call_sid}_{datetime.datetime.now().strftime(TIMESTAMP_FORMAT)}"
				)
				response = await self._upload_recording(
					audio=audio,
					call_sid=call_sid,
					recording_id=recording_identifier,
					sample_rate=sample_rate,
					num_channels=num_channels,
				)
				logger.info("Recording upload completed", status=response.status)
			except Exception as exc:
				logger.error(
					"Recording upload error",
					call_sid=call_sid,
					error=str(exc),
				)
				audit_logger.recording_event(
					AuditEventTypes.RECORDING_FAILED,
					call_sid,
					success=False,
					metadata={"error_code": "REC_UPLOAD_FAILED", "error_message": str(exc)},
				)

		logger.info(
			"AudioBufferProcessor created for recording",
			call_sid=call_sid,
			sample_rate=self.sample_rate,
			num_channels=self.num_channels,
		)

		self._processor = audio_buffer
		return audio_buffer

	async def stop_recording(self) -> None:
		"""Stop recording and trigger the on_audio_data event."""
		if self._processor:
			await self._processor.stop_recording()
			logger.info("Recording stopped")

	@staticmethod
	def initialize(config: "TransportConfig") -> tuple[AudioBufferProcessor, "Recorder"] | None:
		"""
		Initialize a Recorder and create an AudioBufferProcessor.

		Returns a tuple of (processor, recorder) so the caller can:
		1. Add the processor to the pipeline
		2. Call recorder.stop_recording() before disconnect

		Note: HTTP client cleanup is handled by the shared HttpClientManager.
		"""
		if not config.record:
			return None

		logger.info("Recording enabled for call", call_sid=config.call_sid)

		recorder = Recorder(
			sample_rate=DEFAULT_SAMPLE_RATE,
			audio_format=DEFAULT_AUDIO_FORMAT,
			num_channels=DEFAULT_NUM_CHANNELS,
		)

		processor = recorder.create_processor(
			call_sid=config.call_sid or "unknown",
		)

		return processor, recorder
