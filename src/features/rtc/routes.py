# pyright: reportUnusedFunction = false
from fastapi import APIRouter, BackgroundTasks, Request
from pipecat.transports.smallwebrtc.request_handler import SmallWebRTCRequest

from vox_signal.features.rtc.controller import WebRTCController


def create_rtc_router() -> APIRouter:
	router = APIRouter(prefix="/rtc", tags=["Remote Procedure Call"])
	controller = WebRTCController()

	@router.post("/offer")
	async def offer(
		request: Request,
		rtc_request: SmallWebRTCRequest,
		task: BackgroundTasks,
	) -> dict[str, str] | None:
		agent_id = request.query_params.get("agent_id", "agent:3wtut1b9k5rjexin7yt5")

		return await controller.offer(
			request=rtc_request,
			task=task,
			agent_id=agent_id,
		)

	return router
