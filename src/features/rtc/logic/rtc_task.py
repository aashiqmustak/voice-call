import asyncio
from typing import override

from pipecat.transports.base_transport import TransportParams
from pipecat.transports.smallwebrtc.connection import SmallWebRTCConnection
from pipecat.transports.smallwebrtc.transport import SmallWebRTCTransport
from pydantic import BaseModel, ConfigDict

from vox_signal.adapter.adapters.llm_adapter import OpenRouterAdapter
from vox_signal.adapter.adapters.stt_adapter import WhisperSTTAdapter
from vox_signal.adapter.adapters.tts_adapter import PiperTextToSpeechAdapter
from vox_signal.adapter.runner import VoxRunner
from vox_signal.adapter.session import RTCTransportConfig, SessionState
from vox_signal.core.task import Task
from vox_signal.services.agent_service import AgentService


class RTCInput(BaseModel):
	connection: SmallWebRTCConnection

	agent_id: str
	call_sid: str

	model_config = ConfigDict(arbitrary_types_allowed=True)  # pyright: ignore[reportUnannotatedClassAttribute]


class RTCOutput(BaseModel):
	pass


class RTCTask(Task[RTCInput, RTCOutput]):
	@override
	async def run(self, args: RTCInput) -> RTCOutput:
		agent = await AgentService.get(args.agent_id)

		transport = SmallWebRTCTransport(
			webrtc_connection=args.connection,
			params=TransportParams(
				audio_in_enabled=True,
				audio_out_enabled=True,
			),
		)

		session_state = SessionState(args.call_sid, agent=agent)

		# Pass session_state to LLM setup so EndConversation tool can access it
		# Run LLM, STT, and TTS setup in parallel for faster initialization
		llm, stt, tts = await asyncio.gather(
			OpenRouterAdapter.setup(agent.llm.name, session_state=session_state),
			WhisperSTTAdapter.setup(),
			PiperTextToSpeechAdapter.setup(agent.voice.model.name, agent.voice.speed),
		)

		context = OpenRouterAdapter.context(
			prompt=agent.prompt,
			greetings=agent.greetings,
		)

		runner = VoxRunner()
		config = RTCTransportConfig(
			stt=stt,
			llm=llm,
			tts=tts,
			context=context,
			call_sid=args.call_sid,
			record=agent.privacy.record,
			session_state=session_state,
		)

		await runner.run(transport=transport, config=config)

		return RTCOutput()
