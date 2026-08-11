import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from backend.main import app
from backend.services.places_service import PlacesService
from backend.services.distance_service import DistanceMatrixService
from backend.services.mlp_service import MLPCafeScoringService

client = TestClient(app)

# Mock 20 cafes from Places API
MOCK_20_CAFES = [
    {
        "place_id": f"cafe_{i:02d}",
        "name": f"Cafe Number {i}",
        "geometry": {"location": {"lat": 10.7700 + (i * 0.001), "lng": 106.7000 + (i * 0.001)}},
        "rating": 4.0 + (i % 5) * 0.2,
        "user_ratings_total": 50 + i * 25,
        "price_level": 2,
        "vicinity": f"Address {i}"
    }
    for i in range(1, 21)
]


@patch.object(DistanceMatrixService, "get_travel_times")
@patch.object(PlacesService, "search_nearby_cafes")
def test_maximum_10_final_cafes_returned(mock_places, mock_distance):
    mock_places.return_value = MOCK_20_CAFES
    mock_distance.return_value = {f"cafe_{i:02d}": [8.0, 10.0] for i in range(1, 11)}

    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})
    client.post(f"/api/session/{session_code}/join", json={"nickname": "Bob", "latitude": 10.7800, "longitude": 106.6950})

    response = client.get(f"/api/session/{session_code}/cafes?algorithm_mode=MIN_SUM")
    assert response.status_code == 200
    data = response.json()

    # 20 cafes were discovered & scored, but final response MUST contain exactly 10 cafes
    assert len(data["cafes"]) == 10


@patch.object(DistanceMatrixService, "get_travel_times")
@patch.object(PlacesService, "search_nearby_cafes")
def test_recommendation_rank_metadata_and_desc_order(mock_places, mock_distance):
    mock_places.return_value = MOCK_20_CAFES[:5]
    mock_distance.return_value = {f"cafe_{i:02d}": [5.0 + i, 8.0 + i] for i in range(1, 6)}

    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})

    response = client.get(f"/api/session/{session_code}/cafes")
    assert response.status_code == 200
    data = response.json()

    cafes = data["cafes"]
    assert len(cafes) == 5

    # Check recommendation_rank values are 1, 2, 3, 4, 5
    ranks = [c["recommendation_rank"] for c in cafes]
    assert ranks == [1, 2, 3, 4, 5]

    # Check match_scores are in DESCENDING order
    scores = [c["match_score"] for c in cafes]
    assert scores == sorted(scores, reverse=True)


@patch.object(DistanceMatrixService, "get_travel_times")
@patch.object(PlacesService, "search_nearby_cafes")
def test_less_than_10_cafes_handling(mock_places, mock_distance):
    mock_places.return_value = MOCK_20_CAFES[:3]
    mock_distance.return_value = {f"cafe_{i:02d}": [6.0, 9.0] for i in range(1, 4)}

    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})

    response = client.get(f"/api/session/{session_code}/cafes")
    assert response.status_code == 200
    data = response.json()

    assert len(data["cafes"]) == 3
    assert [c["recommendation_rank"] for c in data["cafes"]] == [1, 2, 3]


@patch.object(DistanceMatrixService, "get_travel_times")
@patch.object(PlacesService, "search_nearby_cafes")
def test_zero_cafes_response(mock_places, mock_distance):
    mock_places.return_value = []

    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})

    response = client.get(f"/api/session/{session_code}/cafes")
    assert response.status_code == 200
    data = response.json()

    assert data["cafes"] == []
    assert "No cafes found" in data["message"]


@patch.object(MLPCafeScoringService, "score_cafes")
@patch.object(PlacesService, "search_nearby_cafes")
def test_mlp_failure_fallback_ranking(mock_places, mock_mlp_score):
    mock_places.return_value = MOCK_20_CAFES[:4]

    def mock_fallback(cafes):
        for c in cafes:
            c.match_score = None
        cafes.sort(key=lambda c: c.distance_from_meeting_point_km)
        return cafes

    mock_mlp_score.side_effect = mock_fallback

    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})

    response = client.get(f"/api/session/{session_code}/cafes")
    assert response.status_code == 200
    data = response.json()

    cafes = data["cafes"]
    assert len(cafes) == 4
    for c in cafes:
        assert c["match_score"] is None
    # Ranks should still be 1, 2, 3, 4
    assert [c["recommendation_rank"] for c in cafes] == [1, 2, 3, 4]


@patch.object(DistanceMatrixService, "get_travel_times")
@patch.object(PlacesService, "search_nearby_cafes")
def test_five_minute_caching(mock_places, mock_distance):
    mock_places.return_value = MOCK_20_CAFES[:2]
    mock_distance.return_value = {"cafe_01": [5.0], "cafe_02": [6.0]}

    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})

    # First request
    res1 = client.get(f"/api/session/{session_code}/cafes?algorithm_mode=MIN_SUM")
    assert res1.status_code == 200
    assert mock_places.call_count == 1

    # Second request (cached)
    res2 = client.get(f"/api/session/{session_code}/cafes?algorithm_mode=MIN_SUM")
    assert res2.status_code == 200
    assert mock_places.call_count == 1  # Not called again


@patch.object(DistanceMatrixService, "get_travel_times")
@patch.object(PlacesService, "search_nearby_cafes")
def test_full_pipeline_across_all_algorithms(mock_places, mock_distance):
    mock_places.return_value = MOCK_20_CAFES
    mock_distance.return_value = {f"cafe_{i:02d}": [8.0, 12.0] for i in range(1, 11)}

    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})
    client.post(f"/api/session/{session_code}/join", json={"nickname": "Bob", "latitude": 10.7800, "longitude": 106.6950})

    for mode in ["MIN_SUM", "MIN_MAX", "WEIGHTED"]:
        res = client.get(f"/api/session/{session_code}/cafes?algorithm_mode={mode}")
        assert res.status_code == 200
        data = res.json()
        assert data["algorithm"] == mode
        assert len(data["cafes"]) == 10
        assert [c["recommendation_rank"] for c in data["cafes"]] == list(range(1, 11))
