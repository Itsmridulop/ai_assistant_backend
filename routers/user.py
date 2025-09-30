import logging

from fastapi import APIRouter, Depends, Query, HTTPException, status
from models.user import ConnectUser, User
from database import db
from utils import get_current_user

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
    username: str = Query(..., description="Username to filter users by"),
):
    """
    Retrieve all users with a matching connected_by IP address.
    """
    users_collection = db["users"]
    cursor = users_collection.find({"connected_by": username})
    logger.warning(f"Retrieving users with connected_by IP: {username}")
    users = []
    async for user in cursor:
        user_data = {
            "username": user["username"],
            "ip_address": user["ip_address"],
        }
        users.append(User(**user_data))
    if not users:
        logger.info(f"No users found with connected_by IP: {username}")
    return users

@router.post('/')
async def connect_user(request: ConnectUser, current_user: User = Depends(get_current_user)):
    try:
        logger.info(f"User {current_user.username} is connecting to user {request.username}")
        existing_user = await db['users'].find_one({"username": request.username})
        
        if not existing_user:
            raise HTTPException(status_code=404, detail="User not found")
        
        await db['users'].update_one(
            {"username": request.username},
            {"$addToSet": {"requested_by": current_user.username}} 
        )

        updated_user = await db['users'].find_one({"username": request.username})
        
        return {
            "message": "User connection updated successfully",
            "user": {
                "username": updated_user["username"],
                "requested_by": updated_user.get("requested_by", [])
            }
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@router.post("/accept")
async def accept_connection(
    user: ConnectUser,
    current_user: dict = Depends(get_current_user)
):
    requested_user = db['users'].find_one({"username": user.username})
    if not requested_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requested user not found"
        )

    await db['users'].update_one(
        {"username": current_user.username},
        {
            "$set": {
                "connected_by": user.username,
                "requested_by": []
            }
        }
    )

    return {
        "message": f"Connection request from {user.username} accepted successfully",
        "connect_by": user.username
    }

@router.post("/delete-request")
async def delete_request(
    user: ConnectUser,
    current_user: dict = Depends(get_current_user)
):
    await db['users'].update_one(
        {"username": current_user.username},
        {
            "$pull": {
                "requested_by": user.username
            }
        }
    )

    return {
        "message": f"Connection request from {user.username} removed successfully from {current_user.username}"
    }


