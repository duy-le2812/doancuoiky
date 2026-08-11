import os
import urllib.request
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_full_recommendation_lifecycle_all_algorithm_modes():
    os.environ["GOOGLE_MAPS_MODE"] = "mock"

    # Step 1: Create session
    create_res = client.post("/api/session/create", json={"host_id": 1})
    assert create_res.status_code == 201
    code = create_res.json()["session_code"]

    # Step 2: Join 3 participants around HCM City
    participants = [
        {"nickname": "Participant A", "latitude": 10.7769, "longitude": 106.7009},
        {"nickname": "Participant B", "latitude": 10.7800, "longitude": 106.6950},
        {"nickname": "Participant C", "latitude": 10.8000, "longitude": 106.7100}
    ]

    for p in participants:
        join_res = client.post(f"/api/session/{code}/join", json=p)
        assert join_res.status_code == 201

    # Step 3: Test full pipeline across MIN_SUM, MIN_MAX, and WEIGHTED modes
    for mode in ["MIN_SUM", "MIN_MAX", "WEIGHTED"]:
        res = client.get(f"/api/session/{code}/cafes?algorithm_mode={mode}")
        assert res.status_code == 200

        data = res.json()
        assert data["algorithm"] == mode
        assert "meeting_point" in data
        assert len(data["cafes"]) <= 10
        assert len(data["cafes"]) > 0

        cafes = data["cafes"]
        # Verify recommendation_rank is 1..N
        ranks = [c["recommendation_rank"] for c in cafes]
        assert ranks == list(range(1, len(cafes) + 1))

        # Verify ranking order (match_score DESC if present)
        scores = [c["match_score"] for c in cafes if c["match_score"] is not None]
        if len(scores) == len(cafes):
            assert scores == sorted(scores, reverse=True), f"Cafes must be sorted by match_score DESC in mode {mode}"


def test_zero_external_http_calls_in_mock_mode():
    os.environ["GOOGLE_MAPS_MODE"] = "mock"

    create_res = client.post("/api/session/create", json={"host_id": 1})
    code = create_res.json()["session_code"]

    client.post(f"/api/session/{code}/join", json={"nickname": "User 1", "latitude": 10.77, "longitude": 106.70})
    client.post(f"/api/session/{code}/join", json={"nickname": "User 2", "latitude": 10.78, "longitude": 106.71})

    # Intercept urllib.request.urlopen to ensure 0 external HTTP calls
    with patch("urllib.request.urlopen") as mock_urlopen:
        res = client.get(f"/api/session/{code}/cafes?algorithm_mode=MIN_SUM")
        assert res.status_code == 200
        assert len(res.json()["cafes"]) > 0

        # Assert 0 HTTP network calls made to Google Maps APIs
        assert mock_urlopen.call_count == 0, "No external HTTP calls should be made when GOOGLE_MAPS_MODE=mock"
