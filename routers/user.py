import asyncio
import json
from typing import Dict, Any
from fastapi import APIRouter, WebSocket
from utils import get_system_data

router = APIRouter(
    prefix="/user",
    tags=["user"],
    responses={404: {"description": "Not found"}},
)

@router.get("/")
async def read_users():
    return [{"username": "Foo"}, {"username": "Bar"}]

@router.get("/system-data")
async def system_data() -> Dict[str, Any]:
    return get_system_data()

@router.websocket('/ws')
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = get_system_data()
            res = await websocket.receive_json()
            print(res)
            await websocket.send_text(json.dumps(data))
            await asyncio.sleep(10)
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        await websocket.close()
