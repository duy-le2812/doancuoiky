from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict


class WeightItem(BaseModel):
    participant_id: int = Field(..., description="Participant ID to assign weight")
    weight: float = Field(default=1.0, gt=0.0, description="Positive weighting factor (default: 1.0)")


class CalculateRequest(BaseModel):
    algorithm_mode: str = Field(default="MIN_SUM", description="Algorithm mode: MIN_SUM, MIN_MAX, or WEIGHTED")
    weights: Optional[List[WeightItem]] = Field(default=None, description="Optional list of participant weight overrides")


class LocationPoint(BaseModel):
    latitude: float = Field(..., ge=-90.0, le=90.0, description="Latitude coordinate")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Longitude coordinate")


class CalculateResponse(BaseModel):
    session_code: str
    algorithm: str
    meeting_point: LocationPoint
    participant_count: int
    total_distance_km: float
    average_distance_km: float
    max_distance_km: float
    explanation: List[str]

    model_config = ConfigDict(from_attributes=True)
