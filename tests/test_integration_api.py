import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_recommendation_api_root_and_candidate_contract():
    # Step 1: Create session & add 3 participants
    create_res = client.post("/api/session/create", json={"host_id": 1})
    assert create_res.status_code == 201
    code = create_res.json()["session_code"]

    participants = [
        {"nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009},
        {"nickname": "Bob", "latitude": 10.7800, "longitude": 106.6950},
        {"nickname": "Charlie", "latitude": 10.8000, "longitude": 106.7100}
    ]

    for p in participants:
        join_res = client.post(f"/api/session/{code}/join", json=p)
        assert join_res.status_code == 201

    # Step 2: Fetch recommendations
    response = client.get(f"/api/session/{code}/cafes?algorithm_mode=MIN_SUM")
    assert response.status_code == 200

    data = response.json()

    # Root Level Contract Verification
    assert "session_code" in data and data["session_code"] == code
    assert "algorithm" in data and data["algorithm"] == "MIN_SUM"
    assert "meeting_point" in data
    assert "latitude" in data["meeting_point"] and "longitude" in data["meeting_point"]
    assert "search_radius_meters" in data and isinstance(data["search_radius_meters"], int)
    assert "cafes" in data and isinstance(data["cafes"], list)
    assert "message" in data and (data["message"] is None or isinstance(data["message"], str))

    # Candidate Level Contract Verification
    cafes = data["cafes"]
    assert len(cafes) > 0, "Mock provider should return cafe candidates"
    assert len(cafes) <= 10, "Final API response must contain maximum 10 cafes"

    for idx, cafe in enumerate(cafes):
        # Verify required schema fields
        assert "place_id" in cafe and isinstance(cafe["place_id"], str)
        assert "name" in cafe and isinstance(cafe["name"], str)
        assert "latitude" in cafe and isinstance(cafe["latitude"], float)
        assert "longitude" in cafe and isinstance(cafe["longitude"], float)
        assert "rating" in cafe and (cafe["rating"] is None or isinstance(cafe["rating"], float))
        assert "review_count" in cafe and (cafe["review_count"] is None or isinstance(cafe["review_count"], int))
        assert "price_level" in cafe and (cafe["price_level"] is None or isinstance(cafe["price_level"], int))
        assert "address" in cafe and (cafe["address"] is None or isinstance(cafe["address"], str))
        assert "google_maps_url" in cafe and isinstance(cafe["google_maps_url"], str)
        assert "types" in cafe and isinstance(cafe["types"], list)
        assert "distance_from_meeting_point_km" in cafe and isinstance(cafe["distance_from_meeting_point_km"], float)

        # Travel time fields
        assert "average_travel_time_minutes" in cafe
        assert "max_travel_time_minutes" in cafe
        assert "min_travel_time_minutes" in cafe

        # Recommendation metadata fields
        assert "match_score" in cafe
        if cafe["match_score"] is not None:
            assert 0.0 <= cafe["match_score"] <= 100.0

        assert "recommendation_rank" in cafe
        assert cafe["recommendation_rank"] == idx + 1, f"Expected 1-indexed rank {idx + 1}"

        # No stringified "undefined", "NaN", or "null" leaks
        for key in ["name", "address", "google_maps_url"]:
            val = str(cafe[key])
            assert "undefined" not in val.lower(), f"Leaked undefined in {key}"
            assert "nan" not in val.lower(), f"Leaked nan in {key}"
