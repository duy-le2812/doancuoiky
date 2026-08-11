import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_maps_key_config():
    response = client.get("/api/config/maps-key")
    assert response.status_code == 200
    data = response.json()
    assert "google_maps_api_key" in data


def test_create_session():
    response = client.post("/api/session/create", json={"host_id": 1})
    assert response.status_code == 201
    data = response.json()
    assert "session_code" in data
    assert data["session_code"].startswith("GM-")
    assert "share_url" in data
    assert data["status"] == "waiting"


def test_get_session_details():
    # Create session first
    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    response = client.get(f"/api/session/{session_code}")
    assert response.status_code == 200
    data = response.json()
    assert data["session_code"] == session_code


def test_get_nonexistent_session():
    response = client.get("/api/session/GM-INVALID999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Session not found"


def test_join_session_success():
    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    join_data = {
        "nickname": "Alice",
        "latitude": 10.7769,
        "longitude": 106.7009
    }
    response = client.post(f"/api/session/{session_code}/join", json=join_data)
    assert response.status_code == 201
    data = response.json()
    assert data["nickname"] == "Alice"
    assert data["latitude"] == 10.7769
    assert data["longitude"] == 106.7009


def test_join_session_duplicate_nickname():
    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    join_data = {"nickname": "Bob", "latitude": 10.7800, "longitude": 106.6950}
    client.post(f"/api/session/{session_code}/join", json=join_data)

    # Try joining with duplicate nickname
    response = client.post(f"/api/session/{session_code}/join", json=join_data)
    assert response.status_code == 409
    assert "already taken" in response.json()["detail"]


def test_join_session_empty_nickname():
    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    join_data = {"nickname": "   ", "latitude": 10.7800, "longitude": 106.6950}
    response = client.post(f"/api/session/{session_code}/join", json=join_data)
    assert response.status_code == 400
    assert "cannot be empty" in response.json()["detail"]


def test_join_session_invalid_coordinates():
    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    # Latitude out of bounds (> 90)
    join_data = {"nickname": "Charlie", "latitude": 99.0, "longitude": 106.6950}
    response = client.post(f"/api/session/{session_code}/join", json=join_data)
    assert response.status_code == 422

    # Longitude out of bounds (< -180)
    join_data_lng = {"nickname": "Charlie", "latitude": 10.0, "longitude": -190.0}
    response = client.post(f"/api/session/{session_code}/join", json=join_data_lng)
    assert response.status_code == 422


def test_get_participants_list():
    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    # Join 2 participants
    client.post(f"/api/session/{session_code}/join", json={"nickname": "User1", "latitude": 10.1, "longitude": 106.1})
    client.post(f"/api/session/{session_code}/join", json={"nickname": "User2", "latitude": 10.2, "longitude": 106.2})

    response = client.get(f"/api/session/{session_code}/participants")
    assert response.status_code == 200
    participants = response.json()
    assert len(participants) == 2
    nicknames = [p["nickname"] for p in participants]
    assert "User1" in nicknames
    assert "User2" in nicknames
