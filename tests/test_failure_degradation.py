import os
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.main import app
from backend.services.places_service import PlacesService
from backend.services.distance_service import DistanceMatrixService

client = TestClient(app)


def setup_session_with_participants():
    os.environ["GOOGLE_MAPS_MODE"] = "mock"
    create_res = client.post("/api/session/create", json={"host_id": 1})
    code = create_res.json()["session_code"]
    client.post(f"/api/session/{code}/join", json={"nickname": "User A", "latitude": 10.7769, "longitude": 106.7009})
    client.post(f"/api/session/{code}/join", json={"nickname": "User B", "latitude": 10.7800, "longitude": 106.6950})
    return code


def test_scenario_1_places_api_failure():
    code = setup_session_with_participants()

    with patch.object(PlacesService, "search_nearby_cafes", side_effect=Exception("Places API Error")):
        res = client.get(f"/api/session/{code}/cafes?algorithm_mode=MIN_SUM")
        assert res.status_code == 200
        data = res.json()
        assert data["cafes"] == []
        assert "message" in data


def test_scenario_2_distance_matrix_failure():
    code = setup_session_with_participants()

    with patch.object(DistanceMatrixService, "get_travel_times", return_value=None):
        res = client.get(f"/api/session/{code}/cafes?algorithm_mode=MIN_SUM")
        assert res.status_code == 200
        data = res.json()
        assert len(data["cafes"]) > 0

        # Verify travel metrics are null and MLP candidate pool fallbacks applied
        for cafe in data["cafes"]:
            assert cafe["average_travel_time_minutes"] is None
            assert cafe["max_travel_time_minutes"] is None
            assert cafe["min_travel_time_minutes"] is None
            assert cafe["match_score"] is not None  # Imputation allows scoring to succeed


def test_scenario_3_real_mode_missing_api_key_raises_configuration_error():
    os.environ["GOOGLE_MAPS_MODE"] = "real"
    if "GOOGLE_MAPS_API_KEY" in os.environ:
        del os.environ["GOOGLE_MAPS_API_KEY"]

    with pytest.raises(ValueError) as exc_info:
        PlacesService.search_nearby_cafes(10.7769, 106.7009, 500)
    assert "GOOGLE_MAPS_MODE is 'real' but GOOGLE_MAPS_API_KEY is not configured" in str(exc_info.value)

    with pytest.raises(ValueError) as exc_info_dist:
        DistanceMatrixService.get_travel_times([{"latitude": 10.77, "longitude": 106.70}], [{"place_id": "c1", "latitude": 10.78, "longitude": 106.71}])
    assert "GOOGLE_MAPS_MODE is 'real' but GOOGLE_MAPS_API_KEY is not configured" in str(exc_info_dist.value)

    # Restore mock mode
    os.environ["GOOGLE_MAPS_MODE"] = "mock"


def test_scenario_4_mlp_failure_fallback():
    code = setup_session_with_participants()

    from backend.services.mlp_service import MLPCafeScoringService

    with patch.object(MLPCafeScoringService, "score_cafes", side_effect=Exception("MLP Error")):
        res = client.get(f"/api/session/{code}/cafes?algorithm_mode=MIN_SUM")
        assert res.status_code == 200
        data = res.json()
        cafes = data["cafes"]
        assert len(cafes) > 0

        # Match score must be None
        for c in cafes:
            assert c["match_score"] is None

        # Sorted by Haversine distance ASC
        distances = [c["distance_from_meeting_point_km"] for c in cafes]
        assert distances == sorted(distances), "Cafes must be sorted by Haversine distance ASC when MLP fails"

        # Ranks sequential 1..N
        ranks = [c["recommendation_rank"] for c in cafes]
        assert ranks == list(range(1, len(cafes) + 1))


def test_scenario_5_candidate_boundary_counts():
    os.environ["GOOGLE_MAPS_MODE"] = "mock"

    for count in [0, 1, 3, 10, 20]:
        os.environ["MOCK_CAFE_COUNT"] = str(count)
        code = setup_session_with_participants()

        res = client.get(f"/api/session/{code}/cafes?algorithm_mode=MIN_SUM")
        assert res.status_code == 200
        cafes = res.json()["cafes"]

        if count == 0:
            assert len(cafes) == 0
        elif count in [1, 3, 10]:
            assert len(cafes) == count
            ranks = [c["recommendation_rank"] for c in cafes]
            assert ranks == list(range(1, count + 1))
            if count == 1:
                assert cafes[0]["match_score"] == 50.0  # Single candidate score
        elif count == 20:
            assert len(cafes) == 10, "20 candidates must be sliced to Top 10"
            ranks = [c["recommendation_rank"] for c in cafes]
            assert ranks == list(range(1, 11))

    # Reset mock count
    os.environ["MOCK_CAFE_COUNT"] = "20"


def test_distance_matrix_top10_capping_audit():
    os.environ["GOOGLE_MAPS_MODE"] = "mock"
    os.environ["MOCK_CAFE_COUNT"] = "20"
    code = setup_session_with_participants()

    with patch.object(DistanceMatrixService, "get_travel_times", wraps=DistanceMatrixService.get_travel_times) as spy_dist:
        res = client.get(f"/api/session/{code}/cafes?algorithm_mode=MIN_SUM")
        assert res.status_code == 200

        assert spy_dist.called
        call_args = spy_dist.call_args
        cafes_sent_to_dist = call_args.kwargs.get("cafes") or call_args.args[1]
        assert len(cafes_sent_to_dist) <= 10, "Distance Matrix must receive at most 10 candidates"


def test_cache_isolation_per_algorithm_mode():
    os.environ["GOOGLE_MAPS_MODE"] = "mock"
    code = setup_session_with_participants()

    # 1. Request MIN_SUM
    res_min_sum = client.get(f"/api/session/{code}/cafes?algorithm_mode=MIN_SUM")
    assert res_min_sum.status_code == 200
    data_min_sum = res_min_sum.json()
    assert data_min_sum["algorithm"] == "MIN_SUM"

    # 2. Request MIN_MAX (Must NOT return MIN_SUM cache!)
    res_min_max = client.get(f"/api/session/{code}/cafes?algorithm_mode=MIN_MAX")
    assert res_min_max.status_code == 200
    data_min_max = res_min_max.json()
    assert data_min_max["algorithm"] == "MIN_MAX"

    # 3. Request WEIGHTED (Must NOT return MIN_SUM or MIN_MAX cache!)
    res_weighted = client.get(f"/api/session/{code}/cafes?algorithm_mode=WEIGHTED")
    assert res_weighted.status_code == 200
    data_weighted = res_weighted.json()
    assert data_weighted["algorithm"] == "WEIGHTED"
