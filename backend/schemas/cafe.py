from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict
from backend.schemas.algorithm import LocationPoint


class CafeCandidate(BaseModel):
    place_id: str = Field(..., description="Unique Google Place ID")
    name: str = Field(..., description="Cafe business name")
    latitude: float = Field(..., description="Latitude coordinate")
    longitude: float = Field(..., description="Longitude coordinate")
    rating: Optional[float] = Field(default=None, description="Average rating (1.0 to 5.0)")
    review_count: Optional[int] = Field(default=None, description="Total number of user reviews")
    price_level: Optional[int] = Field(default=None, description="Google price level (0 to 4)")
    address: Optional[str] = Field(default=None, description="Formatted address or vicinity")
    google_maps_url: Optional[str] = Field(default=None, description="Direct URL to Google Maps place page")
    types: List[str] = Field(default_factory=list, description="Place types classification")
    distance_from_meeting_point_km: float = Field(..., description="Haversine distance from meeting point in km")
    average_travel_time_minutes: Optional[float] = Field(default=None, description="Average travel time from all participants in minutes")
    max_travel_time_minutes: Optional[float] = Field(default=None, description="Maximum travel time among participants in minutes")
    min_travel_time_minutes: Optional[float] = Field(default=None, description="Minimum travel time among participants in minutes")
    match_score: Optional[float] = Field(default=None, description="MLP Neural Network Match Score (0.0 to 100.0)")
    recommendation_rank: Optional[int] = Field(default=None, description="Recommendation position rank (1 to 10)")

    model_config = ConfigDict(from_attributes=True)


class CafeSearchResponse(BaseModel):
    session_code: str
    algorithm: str
    meeting_point: LocationPoint
    search_radius_meters: int
    cafes: List[CafeCandidate]
    message: Optional[str] = Field(default=None, description="Optional informational message (e.g. no cafes found)")

    model_config = ConfigDict(from_attributes=True)
