from fastapi import APIRouter

from vox_signal.features.rtc.routes import create_rtc_router
from vox_signal.features.socket.routes import create_socket_router

api = APIRouter(prefix="/api")
api.include_router(create_rtc_router())
api.include_router(create_socket_router())
