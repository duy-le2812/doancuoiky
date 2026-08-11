import os
import json
import urllib.request
import urllib.error
import logging
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("geomeet.distance_matrix")


class DistanceMatrixService:
    """Service encapsulating Google Distance Matrix API communications and travel time extraction."""

    DISTANCE_MATRIX_URL = "https://maps.googleapis.com/maps/api/distancematrix/json"

    @classmethod
    def get_api_key(cls) -> str:
        """Retrieves Google Maps API Key from environment configuration."""
        return os.getenv("GOOGLE_MAPS_API_KEY", "").strip()

    @classmethod
    def get_maps_mode(cls) -> str:
        """Retrieves Google Maps Mode from environment ('mock' or 'real'). Default is 'mock'."""
        mode = os.getenv("GOOGLE_MAPS_MODE", "mock").strip().lower()
        return mode if mode in ["mock", "real"] else "mock"

    @classmethod
    def generate_mock_travel_matrix(
        cls,
        participants: List[Dict[str, Any]],
        cafes: List[Dict[str, Any]]
    ) -> Dict[str, List[float]]:
        """
        Generates deterministic walking travel times (minutes) based on Haversine distance (~4.8 km/h).
        """
        from backend.utils.geography import haversine_distance

        top_cafes = cafes[:10]
        travel_matrix: Dict[str, List[float]] = {}

        for cafe in top_cafes:
            c_lat = cafe.get("latitude")
            c_lng = cafe.get("longitude")
            place_id = cafe.get("place_id")
            if not place_id:
                continue

            participant_times: List[float] = []
            for p in participants:
                p_lat = p.get("latitude")
                p_lng = p.get("longitude")
                if p_lat is not None and p_lng is not None and c_lat is not None and c_lng is not None:
                    dist_km = haversine_distance(p_lat, p_lng, c_lat, c_lng)
                    # Walking speed: 4.8 km/h = 0.08 km/min
                    duration_mins = max(1.0, round(dist_km / 0.08, 1))
                    participant_times.append(duration_mins)
                else:
                    participant_times.append(5.0)

            travel_matrix[place_id] = participant_times

        return travel_matrix

    @classmethod
    def get_travel_times(
        cls,
        participants: List[Dict[str, Any]],
        cafes: List[Dict[str, Any]],
        mode: str = "walking",
        api_key: Optional[str] = None
    ) -> Optional[Dict[str, List[float]]]:
        """
        Calculates travel time matrix between participants (origins) and cafes (destinations).
        """
        if not participants or not cafes:
            return None

        # Enforce maximum 10 cafes sent to Distance Matrix
        top_cafes = cafes[:10]

        maps_mode = cls.get_maps_mode()
        if maps_mode == "mock" and api_key is None:
            return cls.generate_mock_travel_matrix(participants, top_cafes)

        key = api_key if api_key is not None else cls.get_api_key()
        if not key:
            if maps_mode == "real":
                raise ValueError("GOOGLE_MAPS_MODE is 'real' but GOOGLE_MAPS_API_KEY is not configured in .env.")
            return None

        # Build origins: "lat1,lng1|lat2,lng2|..."
        origins_str = "|".join(f"{p['latitude']},{p['longitude']}" for p in participants)

        # Build destinations: "lat1,lng1|lat2,lng2|..."
        destinations_str = "|".join(f"{c['latitude']},{c['longitude']}" for c in top_cafes)

        url = (
            f"{cls.DISTANCE_MATRIX_URL}?"
            f"origins={origins_str}&"
            f"destinations={destinations_str}&"
            f"mode={mode}&"
            f"key={key}"
        )

        try:
            req = urllib.request.Request(url, method="GET")
            req.add_header("User-Agent", "GeoMeet-Backend/1.0")

            with urllib.request.urlopen(req, timeout=10) as response:
                body = response.read().decode("utf-8")
                data = json.loads(body)

            status = data.get("status", "UNKNOWN")
            if status != "OK":
                error_msg = data.get("error_message", f"Distance Matrix returned status: {status}")
                logger.error(f"Google Distance Matrix Error [{status}]: {error_msg}")
                return None

            rows = data.get("rows", [])
            if len(rows) != len(participants):
                logger.error("Distance Matrix row count mismatch.")
                return None

            # Result map: place_id -> List of duration minutes per participant
            travel_matrix: Dict[str, List[float]] = {c["place_id"]: [] for c in top_cafes}

            for p_idx, row in enumerate(rows):
                elements = row.get("elements", [])
                for c_idx, elem in enumerate(elements):
                    if c_idx >= len(top_cafes):
                        break

                    cafe_place_id = top_cafes[c_idx]["place_id"]
                    elem_status = elem.get("status", "UNKNOWN")

                    if elem_status == "OK" and "duration" in elem:
                        duration_seconds = elem["duration"].get("value", 0)
                        duration_minutes = duration_seconds / 60.0
                        travel_matrix[cafe_place_id].append(duration_minutes)

            return travel_matrix

        except urllib.error.URLError as e:
            logger.error(f"Distance Matrix Network Error: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error querying Distance Matrix API: {e}")
            return None
