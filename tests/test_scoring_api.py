import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.main import app
from backend.services.places_service import PlacesService
from backend.services.distance_service import DistanceMatrixService

client = TestClient(app)

MOCK_PLACES_CAFES = [
    {
        "place_id": f"cafe_{i:02d}",
        "name": f"Cafe Spot {i}",
        "geometry": {"location": {"lat": 10.7700 + (i * 0.002), "lng": 106.7000 + (i * 0.002)}},
        "rating": 4.2 + (i % 4) * 0.2,
        "user_ratings_total": 50 + i * 30,
        "price_level": 2,
        "vicinity": f"Street {i}, District 1"
    }
    for i in range(1, 6)
]

MOCK_TRAVEL_TIMES = {
    f"cafe_{i:02d}": [5.0 + i, 10.0 + i] for i in range(1, 6)
}


@patch.object(DistanceMatrixService, "get_travel_times")
@patch.object(PlacesService, "search_nearby_cafes")
def test_end_to_end_scoring_api_min_sum(mock_places, mock_distance):
    mock_places.return_value = MOCK_PLACES_CAFES
    mock_distance.return_value = MOCK_TRAVEL_TIMES

    # 1. Create Session
    res = client.post("/api/session/create", json={"host_id": 1})
    session_code = res.json()["session_code"]

    # 2. Join 2 participants
    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})
    client.post(f"/api/session/{session_code}/join", json={"nickname": "Bob", "latitude": 10.7800, "longitude": 106.6950})

    # 3. Query MIN_SUM
    response = client.get(f"/api/session/{session_code}/cafes?algorithm_mode=MIN_SUM")
    assert response.status_code == 200
    data = response.json()

    assert data["session_code"] == session_code
    assert data["algorithm"] == "MIN_SUM"
    assert "latitude" in data["meeting_point"]
    assert "longitude" in data["meeting_point"]
    assert len(data["cafes"]) == 5

    # Check match_score and DESC ranking
    scores = [c["match_score"] for c in data["cafes"]]
    assert all(s is not None and 0.0 <= s <= 100.0 for s in scores)
    assert scores == sorted(scores, reverse=True)


@patch.object(DistanceMatrixService, "get_travel_times")
@patch.object(PlacesService, "search_nearby_cafes")
def test_end_to_end_scoring_api_min_max(mock_places, mock_distance):
    mock_places.return_value = MOCK_PLACES_CAFES
    mock_distance.return_value = MOCK_TRAVEL_TIMES

    res = client.post("/api/session/create", json={"host_id": 1})
    session_code = res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})
    client.post(f"/api/session/{session_code}/join", json={"nickname": "Bob", "latitude": 10.7800, "longitude": 106.6950})

    response = client.get(f"/api/session/{session_code}/cafes?algorithm_mode=MIN_MAX")
    assert response.status_code == 200
    data = response.json()

    assert data["algorithm"] == "MIN_MAX"
    assert len(data["cafes"]) == 5


@patch.object(DistanceMatrixService, "get_travel_times")
@patch.object(PlacesService, "search_nearby_cafes")
def test_end_to_end_scoring_api_weighted(mock_places, mock_distance):
    mock_places.return_value = MOCK_PLACES_CAFES
    mock_distance.return_value = MOCK_TRAVEL_TIMES

    res = client.post("/api/session/create", json={"host_id": 1})
    session_code = res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})
    client.post(f"/api/session/{session_code}/join", json={"nickname": "Bob", "latitude": 10.7800, "longitude": 106.6950})

    response = client.get(f"/api/session/{session_code}/cafes?algorithm_mode=WEIGHTED")
    assert response.status_code == 200
    data = response.json()

    assert data["algorithm"] == "WEIGHTED"
    assert len(data["cafes"]) == 5
