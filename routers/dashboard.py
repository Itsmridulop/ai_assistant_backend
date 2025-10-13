import socketio, asyncio, logging, os

from livekit.api import LiveKitAPI, AccessToken, VideoGrants
from fastapi import Query
from models.dashboard import CommandPayload
from socketio.async_server import AsyncServer
from pydantic import BaseModel
from agents.client_agent import process_message
from fastapi import APIRouter, HTTPException
from config import LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET
from database import db

# logger = logging.getLogger(__name__)

sio: AsyncServer = socketio.AsyncServer(
    async_mode='asgi',
    cors_allowed_origins="*",
    # logger=True,
    # engineio_logger=True
)
socket_app = socketio.ASGIApp(sio, socketio_path="/api/v1/user/dashboard")

class TokenRequest(BaseModel):
    roomName: str
    participantName: str

router = APIRouter(
    prefix="/api/v1/user/dashboard",
    tags=["users-dashboard"],
)

livekit_api = LiveKitAPI(
    url=os.getenv("LIVEKIT_URL"),
    api_key=os.getenv("LIVEKIT_API_KEY"),
    api_secret=os.getenv("LIVEKIT_API_SECRET"),
)

clients = {}
client_system_data = {}
ip = ''
input_command = ''

async def send_data(sid):
    while True:
        try:
            await sio.emit('send_system_data', client_system_data[f'{ip}'], to=sid)
        except Exception as e:
            break
        await asyncio.sleep(1)

@sio.event
async def connect(sid, environ, auth):
    global ip
    if auth and 'requested_ip' in auth:
        ip = auth['requested_ip']
    sio.start_background_task(send_data, sid)

@sio.event
async def disconnect(sid):
    client_ip = None
    for key, value in clients.items():
        if value == sid:
            client_ip = key
            del clients[key]
            break
    if client_ip and client_ip in client_system_data:
        del client_system_data[client_ip]
    # logger.warning(f"Client disconnected: {sid}")

@sio.event
async def update_system_data(sid, data: dict):
    parent_key = list(data.keys())[0]
    if parent_key not in list(clients.keys()):
        username = data.get('username', None)
        userdata = await db["users"].find_one({"username": username})
        if userdata["ip_address"] != parent_key:
            await db["users"].update_one(
                {"username": username},
                {"$set": {"ip_address": parent_key}}
            )
        clients[parent_key] = sid
    client_system_data.update(data)

@sio.event
async def acknowledge_command(sid, result):
    # logger.warning(f"Command acknowledged by client {sid}: {result}")
    pass

@router.get("/token")
def get_token(identity: str = Query(...), room_name: str = Query("default-room")):
    token = AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
    token.identity = identity
    token.with_grants(VideoGrants(room_join=True, room=room_name))

    jwt_token = token.to_jwt()

    return {"token": jwt_token, "url": LIVEKIT_URL}

@router.post('/command')
async def command(payload: CommandPayload):
    try:
        # logger.warning(f"Processed command: {payload.command}")
        # logger.warning(f"Emitting command to client with IP: {clients[f'{payload.ip_address}']}")
        await sio.emit('execute_command', payload.command, to=clients[f'{payload.ip_address}'])
        return payload.command
    except Exception as e:
        # logger.error(f"Error processing command: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")