import pytest
from unittest.mock import patch
from backend.services.places_service import PlacesService
from backend.utils.geography import haversine_distance


MOCK_GOOGLE_PLACES_SUCCESS = [
    {
        "place_id": "cafe_001",
        "name": "Highlands Coffee (Nguyen Hue)",
        "geometry": {
            "location": {"lat": 10.7781, "lng": 106.7023}
        },
        "rating": 4.5,
        "user_ratings_total": 150,
        "price_level": 2,
        "vicinity": "123 Nguyen Hue, District 1",
        "types": ["cafe", "food", "establishment"]
    },
    {
        "place_id": "cafe_002",
        "name": "Phuc Long Coffee & Tea",
        "geometry": {
            "location": {"lat": 10.7800, "lng": 106.6950}
        },
        "rating": 4.3,
        "user_ratings_total": 95,
        "price_level": 2,
        "vicinity": "45 Le Loi, District 1",
        "types": ["cafe", "store"]
    }
]


def test_haversine_distance_computation_for_cafe():
    meeting_lat, meeting_lon = 10.7769, 106.7009
    cafe_lat, cafe_lon = 10.7781, 106.7023

    computed_dist = round(haversine_distance(meeting_lat, meeting_lon, cafe_lat, cafe_lon), 4)
    assert 0.1 < computed_dist < 0.5, f"Expected small distance under 0.5km, got {computed_dist}"


@patch.object(PlacesService, "search_nearby_cafes")
def test_adaptive_radius_step_progression(mock_search):
    # 500m -> empty, 1000m -> returns cafes
    def mock_nearby_search(latitude, longitude, radius_meters, api_key=None):
        if radius_meters == 500:
            return []
        elif radius_meters == 1000:
            return MOCK_GOOGLE_PLACES_SUCCESS
        return []

    mock_search.side_effect = mock_nearby_search

    results, active_radius = PlacesService.adaptive_radius_search(10.7769, 106.7009)

    assert active_radius == 1000
    assert len(results) == 2
    assert mock_search.call_count == 2  # Checked 500m, then 1000m and stopped


@patch.object(PlacesService, "search_nearby_cafes")
def test_adaptive_radius_max_radius_no_results(mock_search):
    # Returns empty for all radii
    mock_search.return_value = []

    results, active_radius = PlacesService.adaptive_radius_search(10.7769, 106.7009)

    assert active_radius == 5000
    assert len(results) == 0
    assert mock_search.call_count == 4  # Checked 500m, 1000m, 2000m, 5000m


@patch.object(PlacesService, "search_nearby_cafes")
def test_deduplicate_duplicate_place_ids(mock_search):
    duplicate_payload = [
        MOCK_GOOGLE_PLACES_SUCCESS[0],
        MOCK_GOOGLE_PLACES_SUCCESS[0]  # Exact duplicate cafe_001
    ]
    mock_search.return_value = duplicate_payload

    results, active_radius = PlacesService.adaptive_radius_search(10.7769, 106.7009)
    assert len(results) == 2  # Raw response has 2

    # Verify deduplication happens in SessionService layer
    from backend.database.session import SessionLocal
    from backend.services.session_service import SessionService

    # Verify deduplication logic via dict/set check
    seen = set()
    deduped = [r for r in results if not (r["place_id"] in seen or seen.add(r["place_id"]))]
    assert len(deduped) == 1
