import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.main import app
from backend.services.places_service import PlacesService

client = TestClient(app)

MOCK_CAFES = [
    {
        "place_id": "cafe_d1_01",
        "name": "The Coffee House - Le Duan",
        "geometry": {"location": {"lat": 10.7810, "lng": 106.6990}},
        "rating": 4.6,
        "user_ratings_total": 310,
        "price_level": 2,
        "vicinity": "Le Duan, District 1"
    },
    {
        "place_id": "cafe_d1_02",
        "name": "Trung Nguyen Legend",
        "geometry": {"location": {"lat": 10.7775, "lng": 106.7015}},
        "rating": 4.4,
        "user_ratings_total": 180,
        "price_level": 3,
        "vicinity": "Dong Khoi, District 1"
    }
]


@patch.object(PlacesService, "search_nearby_cafes")
def test_get_cafes_success(mock_search):
    mock_search.return_value = MOCK_CAFES

    # 1. Create Session
    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    # 2. Join 2 participants
    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})
    client.post(f"/api/session/{session_code}/join", json={"nickname": "Bob", "latitude": 10.7800, "longitude": 106.6950})

    # 3. Call GET /api/session/{code}/cafes
    response = client.get(f"/api/session/{session_code}/cafes?algorithm_mode=MIN_SUM")
    assert response.status_code == 200
    data = response.json()

    assert data["session_code"] == session_code
    assert data["algorithm"] == "MIN_SUM"
    assert "meeting_point" in data
    assert data["search_radius_meters"] == 500
    assert len(data["cafes"]) == 2

    # Verify cafes are sorted by match_score DESC
    c1_score = data["cafes"][0]["match_score"]
    c2_score = data["cafes"][1]["match_score"]
    assert c1_score >= c2_score


@patch.object(PlacesService, "search_nearby_cafes")
def test_get_cafes_no_results_within_5km(mock_search):
    mock_search.return_value = []

    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})
    client.post(f"/api/session/{session_code}/join", json={"nickname": "Bob", "latitude": 10.7800, "longitude": 106.6950})

    response = client.get(f"/api/session/{session_code}/cafes")
    assert response.status_code == 200
    data = response.json()

    assert data["cafes"] == []
    assert data["search_radius_meters"] == 5000
    assert "No cafes found within 5 km" in data["message"]


def test_get_cafes_nonexistent_session_404():
    response = client.get("/api/session/GM-NONEXISTENT99/cafes")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_get_cafes_no_participants_400():
    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    response = client.get(f"/api/session/{session_code}/cafes")
    assert response.status_code == 400
    assert "no participants" in response.json()["detail"].lower()
