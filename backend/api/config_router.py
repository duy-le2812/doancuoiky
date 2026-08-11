import os
from fastapi import APIRouter
from dotenv import load_dotenv

load_dotenv()

router = APIRouter(prefix="/api/config", tags=["Config"])


@router.get("/maps-key")
def get_maps_api_key():
    """Returns Google Maps API Key from environment configuration."""
    api_key = os.getenv("GOOGLE_MAPS_API_KEY", "")
    return {"google_maps_api_key": api_key}
