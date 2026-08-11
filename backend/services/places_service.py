import os
import json
import urllib.request
import urllib.error
import logging
from typing import List, Dict, Any, Tuple, Optional
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("geomeet.places")


class PlacesService:
    """Service encapsulating Google Places API communications and Adaptive Radius Search."""

    NEARBY_SEARCH_URL = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
    DEFAULT_RADII = [500, 1000, 2000, 5000]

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
    def generate_mock_cafes(cls, latitude: float, longitude: float, count: int = 20) -> List[Dict[str, Any]]:
        """
        Generates deterministic mock raw place candidates surrounding (latitude, longitude).
        """
        if count <= 0:
            return []

        names = [
            "Highlands Coffee", "The Coffee House", "Trung Nguyen Legend", "Phuc Long Coffee & Tea",
            "Katinat Saigon Kafe", "Starbucks", "Cong Caphe", "Cheese Coffee",
            "Passio Coffee", "Gong Cha", "Koi Thé", "Urban Station",
            "Effoc Coffee", "L'Usine", "Workshop Coffee", "Runam Bistro",
            "Shin Coffee", "Bosgaurus Coffee", "Miyama Cafe", "S'mores Saigon Caffe"
        ]

        mock_results = []
        for i in range(1, count + 1):
            place_id = f"mock_cafe_{i:02d}"
            name = names[(i - 1) % len(names)]
            if i > len(names):
                name = f"{name} #{i}"

            # Deterministic offset surrounding meeting point
            lat_offset = (i * 0.0012) * (1 if i % 2 == 1 else -1)
            lng_offset = (i * 0.0015) * (1 if i % 3 == 0 else -1)

            cafe_lat = round(latitude + lat_offset, 6)
            cafe_lng = round(longitude + lng_offset, 6)

            rating = round(4.0 + (i % 5) * 0.2, 1)
            review_count = 50 + i * 45
            price_level = (i % 3) + 1

            mock_results.append({
                "place_id": place_id,
                "name": name,
                "geometry": {
                    "location": {"lat": cafe_lat, "lng": cafe_lng}
                },
                "rating": rating,
                "user_ratings_total": review_count,
                "price_level": price_level,
                "vicinity": "District 1, Ho Chi Minh City",
                "types": ["cafe", "food", "establishment"]
            })

        return mock_results

    @classmethod
    def search_nearby_cafes(
        cls,
        latitude: float,
        longitude: float,
        radius_meters: int,
        api_key: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Performs Google Places Nearby Search query or uses Mock Provider based on GOOGLE_MAPS_MODE.
        """
        mode = cls.get_maps_mode()

        if mode == "mock" and api_key is None:
            mock_count_env = os.getenv("MOCK_CAFE_COUNT", "20").strip()
            try:
                mock_count = int(mock_count_env)
            except ValueError:
                mock_count = 20
            return cls.generate_mock_cafes(latitude, longitude, count=mock_count)

        key = api_key if api_key is not None else cls.get_api_key()
        if not key:
            if mode == "real":
                raise ValueError("GOOGLE_MAPS_MODE is 'real' but GOOGLE_MAPS_API_KEY is not configured in .env.")
            return []

        url = (
            f"{cls.NEARBY_SEARCH_URL}?"
            f"location={latitude},{longitude}&"
            f"radius={radius_meters}&"
            f"type=cafe&"
            f"key={key}"
        )

        try:
            req = urllib.request.Request(url, method="GET")
            req.add_header("User-Agent", "GeoMeet-Backend/1.0")

            with urllib.request.urlopen(req, timeout=10) as response:
                body = response.read().decode("utf-8")
                data = json.loads(body)

            status = data.get("status", "UNKNOWN")

            if status == "OK":
                return data.get("results", [])
            elif status == "ZERO_RESULTS":
                return []
            else:
                error_msg = data.get("error_message", f"Google Places API returned status: {status}")
                logger.error(f"Google Places API Error [{status}]: {error_msg}")
                return []

        except urllib.error.URLError as e:
            logger.error(f"Google Places Network/URL Error: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error querying Google Places API: {e}")
            return []

    @classmethod
    def adaptive_radius_search(
        cls,
        latitude: float,
        longitude: float,
        radii: Optional[List[int]] = None,
        api_key: Optional[str] = None
    ) -> Tuple[List[Dict[str, Any]], int]:
        """
        Executes Adaptive Radius Search algorithm across radii sequence [500m, 1000m, 2000m, 5000m].
        Stops on the first radius yielding cafe results.
        
        Args:
            latitude: Meeting point latitude.
            longitude: Meeting point longitude.
            radii: Sequence of search radii in meters.
            api_key: Optional API key override.
            
        Returns:
            Tuple of (raw_place_results_list, active_radius_meters).
        """
        search_radii = radii or cls.DEFAULT_RADII
        final_radius = search_radii[-1] if search_radii else 5000

        for radius in search_radii:
            results = cls.search_nearby_cafes(
                latitude=latitude,
                longitude=longitude,
                radius_meters=radius,
                api_key=api_key
            )
            if results:
                return (results, radius)

        return ([], final_radius)
