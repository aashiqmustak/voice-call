# pyright: reportUnknownMemberType = false

from fastapi import Request, WebSocket
from pipecat.serializers.plivo import PlivoFrameSerializer
from pipecat.serializers.protobuf import ProtobufFrameSerializer
from pipecat.serializers.twilio import TwilioFrameSerializer
from pydantic import BaseModel
from twilio.rest import Client as TwilioClient  # type: ignore
from twilio.twiml.voice_response import Connect, Stream, VoiceResponse  # type: ignore

from vox_signal.core.config import settings
from vox_signal.core.logging import audit_logger
from vox_signal.core.logging.events import AuditEventTypes
from vox_signal.core.utils import logger
from vox_signal.features.socket.logic.socket_task import SocketInput, SocketTask


class DialoutRequest(BaseModel):
	"""
	Request data for initiating a dial-out call.

	Add any custom data here needed for the call. For example,
	you may add customer information, campaign data, or call context.

	Attributes:
		to_number (str): The phone number to dial (E.164 format recommended).
		from_number (str): The Twilio phone number to call from (E.164 format).

	"""

	to_number: str
	from_number: str


class TwilioCallResult(BaseModel):
	"""
	Result of a Twilio call.

	Attributes:
		call_sid (str): The unique call SID of the initiated call.
		to_number (str): The phone number that was dialed.
		from_number (str): The phone number that initiated the call.

	"""

	call_sid: str | None
	to_number: str
	from_number: str


class DialoutResponse(BaseModel):
	"""
	Response from the dialout endpoint.

	Attributes:
		call_sid (str): The unique call SID of the initiated call.
		status (str): The status of the call initiation (e.g., "call_initiated").
		to_number (str): The phone number that was dialed.
		from_number (str): The phone number that initiated the call.

	"""

	call_sid: str | None = None
	status: str
	to_number: str
	from_number: str


class TwimlRequest(BaseModel):
	"""
	Request data for generating TwiML.

	Attributes:
		to_number (str): The phone number being called.
		from_number (str): The phone number calling from.

	"""

	to_number: str | None = None
	from_number: str | None = None


_twilio_client: TwilioClient | None = None


def _get_twilio_client() -> TwilioClient:
	global _twilio_client  # noqa: PLW0603
	if _twilio_client is None:
		_twilio_client = TwilioClient(settings.twilio.ACCOUNT_SID, settings.twilio.AUTH_TOKEN)
	return _twilio_client


class SocketController:
	@staticmethod
	async def make_twilio_call(
		dialout_request: DialoutRequest,
		request: Request,
	) -> TwilioCallResult:
		"""
		Initiate an outbound call via Twilio API.

		Creates a Twilio call that will request TwiML from the /twiml endpoint,
		which then connects the call to the WebSocket endpoint for bot handling.

		Args:
			dialout_request (DialoutRequest): Object containing call details including
				to_number and from_number.
			request (Request): FastAPI request object for constructing URLs.

		Returns:
			TwilioCallResult: Result containing the call SID and destination number.

		Raises:
			ValueError: If required environment variables are missing.

		"""
		to_number = dialout_request.to_number
		from_number = dialout_request.from_number
		logger.info(
			f"Initiating outbound call from {audit_logger.mask_phone(from_number)} to {audit_logger.mask_phone(to_number)}",
		)
		base_url = f"{request.url.scheme}://{request.url.netloc}"
		twiml_url = f"{base_url}/api/socket/twiml?to_number={to_number}&from_number={from_number}"

		client = _get_twilio_client()
		call_sid = None
		try:
			call = client.calls.create(
				to=to_number,
				from_=from_number,
				url=twiml_url,
				method="POST",
				machine_detection="Enable",
				status_callback="https://confident-steel.outray.app/phone/twilio",
				status_callback_method="POST",
				status_callback_event=[
					"queued",
					"initiated",
					"ringing",
					"in-progress",
					"answered",
					"completed",
					"busy",
					"failed",
					"no-answer",
				],
			)
			call_sid = call.sid
			if not call_sid:
				raise ValueError("Twilio call creation did not return a call_sid")

			logger.info(f"Outbound call initiated successfully. Call SID: {call_sid}")

			audit_logger.call_event(
				AuditEventTypes.CALL_INITIATED,
				call_sid,
				success=True,
				metadata={
					"direction": "outbound",
					"from": audit_logger.mask_phone(from_number),
					"to": audit_logger.mask_phone(to_number),
				},
			)

			return TwilioCallResult(call_sid=call_sid, to_number=to_number, from_number=from_number)
		except Exception as exc:
			error_code = getattr(exc, "code", None) or "TWILIO_API_ERROR"
			audit_logger.call_event(
				AuditEventTypes.CALL_FAILED,
				call_sid or "unknown",
				success=False,
				metadata={
					"direction": "outbound",
					"from": audit_logger.mask_phone(from_number),
					"to": audit_logger.mask_phone(to_number),
					"error_code": error_code,
				},
			)
			raise

	@staticmethod
	async def generate_twiml(request: Request) -> str:
		"""
		Generate TwiML response with WebSocket Stream connection.

		Creates TwiML that instructs Twilio to connect the call to our WebSocket
		endpoint. Call metadata (to_number, from_number) is passed as stream
		parameters, making them available to the bot for customization.


		Returns:
			str: TwiML XML string with Stream connection and parameters.

		"""
		to_number = request.query_params.get("to_number", "").strip()
		from_number = request.query_params.get("from_number", "").strip()

		logger.info(
			f"Generating TwiML | from={audit_logger.mask_phone(from_number)} | to={audit_logger.mask_phone(to_number)}",
		)

		response = VoiceResponse()
		connect = Connect()
		ws_scheme = "wss"
		stream = Stream(url=f"{ws_scheme}://{request.url.netloc}/api/socket/ws")

		stream.parameter(name="to_number", value=to_number)
		stream.parameter(name="from_number", value=from_number)
		stream.parameter(name="direction", value="outbound")

		connect.append(stream)
		response.append(connect)
		response.pause(length=20)

		return str(response)

	@staticmethod
	async def communicate(
		websocket: WebSocket,
		transport: str,
		stream_id: str,
		call_id: str,
		record: bool = True,
	) -> None:
		"""
		WebSocket endpoint for real-time communication.
		"""
		task = SocketTask()
		serializer: ProtobufFrameSerializer | TwilioFrameSerializer | PlivoFrameSerializer
		if transport == "twilio":
			serializer = TwilioFrameSerializer(
				stream_sid=stream_id,
				call_sid=call_id,
				account_sid=settings.twilio.ACCOUNT_SID,
				auth_token=settings.twilio.AUTH_TOKEN,
			)

		elif transport == "plivo":
			serializer = PlivoFrameSerializer(
				stream_id=stream_id,
				call_id=call_id,
				auth_id=settings.plivo.AUTH_ID,
				auth_token=settings.plivo.AUTH_TOKEN,
			)
		else:
			serializer = ProtobufFrameSerializer()

		await task.run(
			SocketInput(
				client=websocket,
				serializer=serializer,
				call_sid=call_id,
				record=record,
			),
		)
