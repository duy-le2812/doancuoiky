from datetime import datetime
from pydantic import BaseModel, Field


class ParticipantJoinRequest(BaseModel):
    nickname: str = Field(..., min_length=1, max_length=50, description="Participant display nickname")
    latitude: float = Field(..., ge=-90.0, le=90.0, description="Latitude coordinate")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Longitude coordinate")


class ParticipantResponse(BaseModel):
    id: int
    session_id: int
    nickname: str
    latitude: float
    longitude: float
    joined_at: datetime

    class Config:
        from_attributes = True
