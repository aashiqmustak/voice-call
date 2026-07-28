from typing import Any
from uuid import uuid4

from fastapi import BackgroundTasks
from pipecat.transports.smallwebrtc.request_handler import (
	SmallWebRTCRequest,
	SmallWebRTCRequestHandler,
)

from vox_signal.features.rtc.logic.rtc_task import RTCInput, RTCTask


class WebRTCController:
	def __init__(self) -> None:
		self.webrtc: SmallWebRTCRequestHandler = SmallWebRTCRequestHandler()

	async def offer(
		self,
		request: SmallWebRTCRequest,
		task: BackgroundTasks,
		agent_id: str,
	) -> dict[str, str] | None:
		rtc_task = RTCTask()

		async def _callback(connection: Any) -> None:
			task.add_task(
				rtc_task.run,
				RTCInput(
					connection=connection,
					agent_id=agent_id,
					call_sid=f"rtc_{uuid4()}",
				),
			)

		return await self.webrtc.handle_web_request(
			request=request,
			webrtc_connection_callback=_callback,
		)
