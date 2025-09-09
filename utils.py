import time
import socket
import getpass
import platform
import requests
import psutil
from database import db
from models.user import User
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional
from config import ACCESS_TOKEN_EXPIRE_MINUTES, SECRET_KEY, ALGORITHM
from jose import jwt, JWTError

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/token")

def get_system_data() -> Dict[str, Any]:
    data = {}

    data["os"] = f"{platform.system()} {platform.release()}"
    data["hostname"] = socket.gethostname()

    boot_time = psutil.boot_time()
    uptime_seconds = time.time() - boot_time
    uptime_str = time.strftime("%H:%M:%S", time.gmtime(uptime_seconds))
    data["uptime"] = f"{uptime_str} (seconds: {uptime_seconds})"

    data["current_user"] = getpass.getuser()

    per_core = psutil.cpu_percent(interval=0.1, percpu=True)
    total_cpu = psutil.cpu_percent(interval=0.1)
    data["cpu_usage"] = {
        "per_core": per_core,
        "total": total_cpu
    }

    memory = psutil.virtual_memory()
    data["ram_usage"] = {
        "total": memory.total,
        "used": memory.used,
        "free": memory.available,
        "percent": memory.percent
    }

    processes = [p.info for p in psutil.process_iter(['pid', 'name', 'username'])]
    data["total_processes"] = len(processes)
    data["processes_list"] = processes[:10]

    services = [p for p in processes if 'systemd' in p['name'].lower() or 'service' in p['name'].lower() or p['username'] == 'root']
    data["num_services"] = len(services)
    data["services_list"] = services[:10]

    addrs = psutil.net_if_addrs()
    local_ip = 'N/A'
    for iface, addr_list in addrs.items():
        if iface != 'lo':
            for addr in addr_list:
                if addr.family == socket.AF_INET:
                    local_ip = addr.address
                    break
            if local_ip != 'N/A':
                break
    data["local_ip"] = local_ip

    try:
        public_ip = requests.get('https://api.ipify.org', timeout=5).text
    except Exception:
        public_ip = 'N/A'
    data["public_ip"] = public_ip

    mac_addr = 'N/A'
    for iface, addr_list in addrs.items():
        if iface != 'lo':
            for addr in addr_list:
                if addr.family == psutil.AF_LINK:
                    mac_addr = addr.address
                    break
            if mac_addr != 'N/A':
                break
    data["mac_address"] = mac_addr

    open_apps = [p for p in processes if p['username'] != 'root' and 'kernel' not in p['name'].lower()]
    data["open_applications"] = open_apps

    for p in psutil.process_iter(['name', 'cpu_percent']):
        p.cpu_percent()
    time.sleep(0.1)
    top_processes = sorted(
        [p.info for p in psutil.process_iter(['name', 'cpu_percent'])],
        key=lambda x: x['cpu_percent'],
        reverse=True
    )[:10]
    data["most_used_applications"] = top_processes

    return data

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Creates a JWT access token. This is used by the /token endpoint.

    Args:
        data (dict): The payload to encode into the token. Must contain a 'sub' claim.
        expires_delta (Optional[timedelta]): How long the token should be valid for.
                                             If None, uses the default from settings.
    Returns:
        str: The encoded JWT.
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=int(ACCESS_TOKEN_EXPIRE_MINUTES))
    
    # 'sub' (subject) claim is standard and crucial for identifying the user
    if "sub" not in to_encode:
        raise ValueError("Payload data must contain a 'sub' claim for the token subject.")
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    # Fetch user from MongoDB (await the result)
    user = await db["users"].find_one({"username": username})
    if user is None:
        raise credentials_exception
    return User(**user)