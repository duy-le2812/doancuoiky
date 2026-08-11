from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class SessionCreateRequest(BaseModel):
    host_id: Optional[int] = Field(default=1, description="Host user ID")


class SessionResponse(BaseModel):
    id: int
    session_code: str
    share_url: str
    host_id: int
    algorithm_mode: str
    status: str
    expires_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True
