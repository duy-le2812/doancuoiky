import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_calculate_min_sum_success():
    # 1. Create session
    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    # 2. Join 3 participants
    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009})
    client.post(f"/api/session/{session_code}/join", json={"nickname": "Bob", "latitude": 10.7800, "longitude": 106.6950})
    client.post(f"/api/session/{session_code}/join", json={"nickname": "Charlie", "latitude": 10.7700, "longitude": 106.7050})

    # 3. Calculate MIN_SUM
    calc_res = client.post(f"/api/session/{session_code}/calculate", json={"algorithm_mode": "MIN_SUM"})
    assert calc_res.status_code == 200
    data = calc_res.json()

    assert data["session_code"] == session_code
    assert data["algorithm"] == "MIN_SUM"
    assert "latitude" in data["meeting_point"]
    assert "longitude" in data["meeting_point"]
    assert data["participant_count"] == 3
    assert data["total_distance_km"] > 0
    assert data["average_distance_km"] > 0
    assert data["max_distance_km"] > 0
    assert len(data["explanation"]) > 0


def test_calculate_min_max_success():
    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 21.0285, "longitude": 105.8542})
    client.post(f"/api/session/{session_code}/join", json={"nickname": "Bob", "latitude": 21.0300, "longitude": 105.8500})

    calc_res = client.post(f"/api/session/{session_code}/calculate", json={"algorithm_mode": "MIN_MAX"})
    assert calc_res.status_code == 200
    data = calc_res.json()
    assert data["algorithm"] == "MIN_MAX"
    assert data["participant_count"] == 2


def test_calculate_weighted_success():
    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    join1 = client.post(f"/api/session/{session_code}/join", json={"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009}).json()
    join2 = client.post(f"/api/session/{session_code}/join", json={"nickname": "Bob", "latitude": 10.7800, "longitude": 106.6950}).json()

    payload = {
        "algorithm_mode": "WEIGHTED",
        "weights": [
            {"participant_id": join1["id"], "weight": 2.0},
            {"participant_id": join2["id"], "weight": 1.0}
        ]
    }
    calc_res = client.post(f"/api/session/{session_code}/calculate", json=payload)
    assert calc_res.status_code == 200
    data = calc_res.json()
    assert data["algorithm"] == "WEIGHTED"


def test_calculate_empty_participants_returns_400():
    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    calc_res = client.post(f"/api/session/{session_code}/calculate", json={"algorithm_mode": "MIN_SUM"})
    assert calc_res.status_code == 400
    assert "no participants" in calc_res.json()["detail"]


def test_calculate_single_participant_returns_exact_location():
    create_res = client.post("/api/session/create", json={"host_id": 1})
    session_code = create_res.json()["session_code"]

    client.post(f"/api/session/{session_code}/join", json={"nickname": "SoloUser", "latitude": 10.7769, "longitude": 106.7009})

    calc_res = client.post(f"/api/session/{session_code}/calculate", json={"algorithm_mode": "MIN_SUM"})
    assert calc_res.status_code == 200
    data = calc_res.json()

    assert data["participant_count"] == 1
    assert data["meeting_point"]["latitude"] == 10.7769
    assert data["meeting_point"]["longitude"] == 106.7009
    assert data["total_distance_km"] == 0.0
    assert data["max_distance_km"] == 0.0


def test_calculate_nonexistent_session_returns_404():
    calc_res = client.post("/api/session/GM-NONEXISTENT99/calculate", json={"algorithm_mode": "MIN_SUM"})
    assert calc_res.status_code == 404
    assert "not found" in calc_res.json()["detail"].lower()
