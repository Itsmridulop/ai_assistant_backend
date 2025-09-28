from pydantic import BaseModel

class CommandPayload(BaseModel):
    command: str
    ip_address: str