import asyncio
import json
import logging

from typing import Dict, Any
from fastapi import APIRouter, WebSocket, Depends, Query, HTTPException
from models.user import User
from database import db
from utils import get_system_data, get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/users",
    tags=["users"],
)

@router.get("/me", response_model=User)
async def read_current_user(current_user: User = Depends(get_current_user)):
    return current_user

@router.get("/")
async def get_users_by_ip(
    ip_address: str = Query(..., description="IP address to filter users by"),
):
    """
    Retrieve all users with a matching connected_by IP address.
    """
    users_collection = db["users"]
    cursor = users_collection.find({"connected_by": ip_address})
    users = []
    async for user in cursor:
        user_data = {
            "username": user["username"],
            "ip_address": user["ip_address"],
        }
        users.append(User(**user_data))
    if not users:
        logger.info(f"No users found with connected_by IP: {ip_address}")
    return users

@router.post('/')
async def connect_user(username: str, current_user: User = Depends(get_current_user)):
    try:
        existing_user = await db['users'].find_one({"username": username})
        
        if not existing_user:
            raise HTTPException(status_code=404, detail="User not found")
        
        await db['users'].update_one(
            {"username": username},
            {"$addToSet": {"requested_by": current_user.username}} 
        )

        updated_user = await db['users'].find_one({"username": username})
        
        return {
            "message": "User connection updated successfully",
            "user": {
                "username": updated_user["username"],
                "requested_by": updated_user.get("requested_by", [])
            }
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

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
