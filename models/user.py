from pydantic import BaseModel
from typing import Optional, List, Dict

class UserLogin(BaseModel):
    username: str
    password: str
    connected_by: Optional[str] = None
    requested_by: Optional[List[str]] = None

class UserSignup(BaseModel):
    username: str
    password: str
    ip_address: str
    confirmPassword: str
    connected_by: Optional[str] = None
    requested_by: Optional[List[str]] = None
    data: Optional[List[Dict]] = None
    command:  Optional[List[Dict]] = None 

class User(BaseModel):
    username: str
    ip_address: str
    requested_by: Optional[List[str]] = None

class ConnectUser(BaseModel):
    username: str
