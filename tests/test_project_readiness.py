import os
import glob
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient

from backend.main import app
from backend.services.places_service import PlacesService
from backend.services.distance_service import DistanceMatrixService

client = TestClient(app)
WORKSPACE_ROOT = os.path.dirname(os.path.dirname(__file__))


def test_mock_mode_starts_without_api_key():
    os.environ["GOOGLE_MAPS_MODE"] = "mock"
    if "GOOGLE_MAPS_API_KEY" in os.environ:
        del os.environ["GOOGLE_MAPS_API_KEY"]

    cafes = PlacesService.search_nearby_cafes(10.7769, 106.7009, 500)
    assert len(cafes) > 0, "Mock Places provider must return cafes without API key"

    p_list = [{"latitude": 10.7769, "longitude": 106.7009}]
    c_list = [{"place_id": "mock_cafe_01", "latitude": 10.7781, "longitude": 106.6994}]
    matrix = DistanceMatrixService.get_travel_times(p_list, c_list)
    assert matrix is not None and "mock_cafe_01" in matrix, "Mock Distance provider must return matrix without API key"


def test_mock_mode_zero_google_http_calls():
    os.environ["GOOGLE_MAPS_MODE"] = "mock"

    create_res = client.post("/api/session/create", json={"host_id": 1})
    code = create_res.json()["session_code"]
    client.post(f"/api/session/{code}/join", json={"nickname": "User 1", "latitude": 10.77, "longitude": 106.70})

    with patch("urllib.request.urlopen") as mock_urlopen:
        res = client.get(f"/api/session/{code}/cafes?algorithm_mode=MIN_SUM")
        assert res.status_code == 200
        assert mock_urlopen.call_count == 0, "Mock mode must make ZERO external HTTP calls"


def test_real_mode_without_api_key_raises_configuration_error():
    os.environ["GOOGLE_MAPS_MODE"] = "real"
    if "GOOGLE_MAPS_API_KEY" in os.environ:
        del os.environ["GOOGLE_MAPS_API_KEY"]

    with pytest.raises(ValueError) as exc1:
        PlacesService.search_nearby_cafes(10.7769, 106.7009, 500)
    assert "GOOGLE_MAPS_MODE is 'real' but GOOGLE_MAPS_API_KEY is not configured" in str(exc1.value)

    with pytest.raises(ValueError) as exc2:
        DistanceMatrixService.get_travel_times(
            [{"latitude": 10.77, "longitude": 106.70}],
            [{"place_id": "c1", "latitude": 10.78, "longitude": 106.71}]
        )
    assert "GOOGLE_MAPS_MODE is 'real' but GOOGLE_MAPS_API_KEY is not configured" in str(exc2.value)

    # Restore mock mode for remaining tests
    os.environ["GOOGLE_MAPS_MODE"] = "mock"


def test_secret_audit_no_hardcoded_api_keys():
    target_prefix = "AI" + "za"  # Avoid self-matching string literal
    search_files = glob.glob(os.path.join(WORKSPACE_ROOT, "**", "*.py"), recursive=True) + \
                   glob.glob(os.path.join(WORKSPACE_ROOT, "**", "*.html"), recursive=True)

    for filepath in search_files:
        if ".venv" in filepath or "venv" in filepath or ".pytest_cache" in filepath or filepath == __file__:
            continue
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
            assert target_prefix not in content, f"Hardcoded Google API key detected in {filepath}"


def test_frontend_google_maps_link_security_attributes():
    index_path = os.path.join(WORKSPACE_ROOT, "frontend", "index.html")
    assert os.path.exists(index_path), "frontend/index.html does not exist"

    with open(index_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert 'target="_blank"' in content, "Google Maps link must feature target='_blank'"
    assert 'rel="noopener noreferrer"' in content, "Google Maps link must feature rel='noopener noreferrer'"
