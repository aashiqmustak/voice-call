from pydantic import BaseModel


class TwilioParams(BaseModel):
	from_number: str = ""
	to_number: str = ""
	direction: str = ""


class WebSocketParams(BaseModel):
	stream_id: str = ""
	call_id: str = ""
	body: TwilioParams | None = None
