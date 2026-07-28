# pyright: reportUnusedFunction = false, reportUnknownMemberType = false
from typing import Any

from fastapi import APIRouter, Request, Response, WebSocket
from fastapi.responses import HTMLResponse
from pipecat.runner.utils import parse_telephony_websocket
from twilio.twiml.voice_response import Connect, Stream, VoiceResponse  # type: ignore

from vox_signal.core.utils import logger
from vox_signal.features.socket.controller import (
	DialoutRequest,
	DialoutResponse,
	SocketController,
)
from vox_signal.features.socket.schema import WebSocketParams


def create_socket_router() -> APIRouter:
	router = APIRouter(prefix="/socket", tags=["WebSocket"])
	controller = SocketController()

	@router.post("/dialout")
	async def dialout(body: DialoutRequest, request: Request) -> DialoutResponse:
		logger.info(f"Received outbound call request from {body.from_number} to {body.to_number}")

		call_result = await controller.make_twilio_call(body, request)

		return DialoutResponse(
			call_sid=call_result.call_sid,
			status="call_initiated",
			to_number=call_result.to_number,
			from_number=call_result.from_number,
		)

	@router.api_route("/twiml", methods=["POST", "GET"])
	async def twiml(request: Request) -> HTMLResponse:
		logger.info("Serving TwiML for outbound call")

		twiml_content = await controller.generate_twiml(request)

		return HTMLResponse(content=twiml_content, media_type="application/xml")

	@router.websocket("/ws")
	async def websocket_endpoint(websocket: WebSocket):
		await websocket.accept()
		transport: str | None = ""
		data: dict[str, Any | str] = {}
		transport, data = await parse_telephony_websocket(websocket)  # pyright: ignore[reportUnknownVariableType]

		assert transport is not None, "Transport must be provided by parse_telephony_websocket"

		params = WebSocketParams.model_validate(data)

		await controller.communicate(
			websocket=websocket,
			transport=transport,
			stream_id=params.stream_id,
			call_id=params.call_id,
			record=True,
		)

	@router.api_route("/webhook", methods=["POST", "GET"])
	async def webhook(
		request: Request,
	) -> Response:
		response: VoiceResponse = VoiceResponse()
		host: str | None = request.url.hostname
		assert host is not None
		form = await request.form()
		connect: Connect = Connect()
		stream: Stream = connect.stream(  # pyright: ignore[reportAssignmentType]
			url=f"wss://{host}/api/socket/ws?transport=twilio",
			status_callback="https://dishonest-fan.outray.app/phone/stream-webhook",
			status_callback_method="POST",
		)
		stream.parameter(name="from", value=form.get("From", ""))
		stream.parameter(name="to", value=form.get("To", ""))
		stream.parameter(name="direction", value=form.get("Direction", ""))
		connect.append(stream)
		response.append(connect)
		return Response(content=str(response), media_type="application/xml")

	return router
