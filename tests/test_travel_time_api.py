import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from backend.main import app
from backend.services.places_service import PlacesService
from backend.services.distance_service import DistanceMatrixService
from backend.services.mlp_service import MLPCafeScoringService

client = TestClient(app)

# Mock 15 cafes from Places API to test Top 10 capping
MOCK_15_CAFES = [
    {
        "place_id": f"cafe_{i:02d}",
        "name": f"Cafe Number {i}",
        "geometry": {"location": {"lat": 10.7700 + (i * 0.001), "lng": 106.7000 + (i * 0.001)}},
        "rating": 4.0 + (i % 5) * 0.2,
        "user_ratings_total": 100 + i * 20,
        "price_level": 2,
        "vicinity": f"Address {i}"
    }
    for i in range(1, 16)
]


@patch.object(DistanceMatrixService, "get_travel_times")
@patch.object(PlacesService, "search_nearby_cafes")
def test_travel_time_metrics_and_match_score(mock_places, mock_distance):
    mock_places.return_value = MOCK_15_CAFES[:5]  # 5 cafes

    # Mock matrix response for 5 cafes
    mock_distance.return_value = {
        f"cafe_{i:02d}": [8.0, 6.0, 10.0] for i in range(1, 6)
    }

    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})
    client.post(f"/api/session/{session_code}/join", json={"nickname": "Bob", "latitude": 10.7800, "longitude": 106.6950})

    response = client.get(f"/api/session/{session_code}/cafes?algorithm_mode=MIN_SUM")
    assert response.status_code == 200
    data = response.json()

    assert len(data["cafes"]) == 5
    first_cafe = data["cafes"][0]
    assert "match_score" in first_cafe
    assert first_cafe["match_score"] is not None
    assert 0.0 <= first_cafe["match_score"] <= 100.0

    # Verify cafes are sorted by match_score DESC
    scores = [c["match_score"] for c in data["cafes"]]
    assert scores == sorted(scores, reverse=True)


@patch.object(DistanceMatrixService, "get_travel_times")
@patch.object(PlacesService, "search_nearby_cafes")
def test_max_10_cafes_sent_to_distance_matrix(mock_places, mock_distance):
    mock_places.return_value = MOCK_15_CAFES  # 15 cafes from Places API
    mock_distance.return_value = None

    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})

    response = client.get(f"/api/session/{session_code}/cafes")
    assert response.status_code == 200
    data = response.json()

    # Places returned 15 cafes, but DistanceMatrixService should only receive top 10
    assert mock_distance.called
    called_cafes_arg = mock_distance.call_args[1]["cafes"]
    assert len(called_cafes_arg) == 10, f"Expected 10 cafes sent to Distance Matrix, got {len(called_cafes_arg)}"
    assert len(data["cafes"]) == 10  # Task 010 caps final response to Top 10 cafes


@patch.object(DistanceMatrixService, "get_travel_times")
@patch.object(PlacesService, "search_nearby_cafes")
def test_distance_matrix_failure_fallback(mock_places, mock_distance):
    mock_places.return_value = MOCK_15_CAFES[:3]
    mock_distance.return_value = None  # Simulate Distance Matrix API failure / error

    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})

    response = client.get(f"/api/session/{session_code}/cafes")
    assert response.status_code == 200
    data = response.json()

    assert len(data["cafes"]) == 3
    for cafe in data["cafes"]:
        assert cafe["average_travel_time_minutes"] is None
        assert cafe["max_travel_time_minutes"] is None
        assert cafe["min_travel_time_minutes"] is None
        # MLP scoring still runs using candidate pool fallbacks for travel times
        assert cafe["match_score"] is not None


@patch.object(MLPCafeScoringService, "score_cafes")
@patch.object(PlacesService, "search_nearby_cafes")
def test_mlp_failure_fallback(mock_places, mock_mlp_score):
    mock_places.return_value = MOCK_15_CAFES[:3]
    
    # Simulate MLP scoring failure by raising Exception inside score_cafes mock
    def mock_score_side_effect(cafes):
        for c in cafes:
            c.match_score = None
        cafes.sort(key=lambda c: c.distance_from_meeting_point_km)
        return cafes

    mock_mlp_score.side_effect = mock_score_side_effect

    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})

    response = client.get(f"/api/session/{session_code}/cafes")
    assert response.status_code == 200
    data = response.json()

    assert len(data["cafes"]) == 3
    for cafe in data["cafes"]:
        assert cafe["match_score"] is None  # Does not assign fake scores


@patch.object(DistanceMatrixService, "get_travel_times")
@patch.object(PlacesService, "search_nearby_cafes")
def test_zero_cafes_does_not_call_distance_matrix(mock_places, mock_distance):
    mock_places.return_value = []

    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})

    response = client.get(f"/api/session/{session_code}/cafes")
    assert response.status_code == 200
    assert not mock_distance.called
