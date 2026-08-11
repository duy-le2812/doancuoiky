import pytest
from unittest.mock import patch, MagicMock
from backend.services.distance_service import DistanceMatrixService


MOCK_MATRIX_SUCCESS_RESPONSE = {
    "status": "OK",
    "origin_addresses": ["Address P1", "Address P2", "Address P3"],
    "destination_addresses": ["Cafe A", "Cafe B"],
    "rows": [
        {
            "elements": [
                {"status": "OK", "duration": {"value": 480, "text": "8 mins"}},   # P1 -> Cafe A: 8 min
                {"status": "OK", "duration": {"value": 720, "text": "12 mins"}}   # P1 -> Cafe B: 12 min
            ]
        },
        {
            "elements": [
                {"status": "OK", "duration": {"value": 360, "text": "6 mins"}},   # P2 -> Cafe A: 6 min
                {"status": "OK", "duration": {"value": 600, "text": "10 mins"}}   # P2 -> Cafe B: 10 min
            ]
        },
        {
            "elements": [
                {"status": "OK", "duration": {"value": 600, "text": "10 mins"}},  # P3 -> Cafe A: 10 min
                {"status": "OK", "duration": {"value": 900, "text": "15 mins"}}   # P3 -> Cafe B: 15 min
            ]
        }
    ]
}


def test_travel_time_metrics_calculation():
    travel_times = [8.0, 6.0, 10.0]

    avg_time = round(sum(travel_times) / len(travel_times), 1)
    max_time = round(max(travel_times), 1)
    min_time = round(min(travel_times), 1)

    assert avg_time == 8.0
    assert max_time == 10.0
    assert min_time == 6.0


@patch("urllib.request.urlopen")
def test_successful_distance_matrix_request(mock_urlopen):
    # Mock urllib response
    mock_response = MagicMock()
    mock_response.read.return_value = json_to_bytes(MOCK_MATRIX_SUCCESS_RESPONSE)
    mock_urlopen.return_value.__enter__.return_value = mock_response

    participants = [
        {"latitude": 10.7769, "longitude": 106.7009},
        {"latitude": 10.7800, "longitude": 106.6950},
        {"latitude": 10.8000, "longitude": 106.7100}
    ]
    cafes = [
        {"place_id": "cafe_A", "latitude": 10.7781, "longitude": 106.7023},
        {"place_id": "cafe_B", "latitude": 10.7820, "longitude": 106.6980}
    ]

    matrix = DistanceMatrixService.get_travel_times(participants, cafes, api_key="fake_key")

    assert matrix is not None
    assert "cafe_A" in matrix
    assert "cafe_B" in matrix
    assert matrix["cafe_A"] == [8.0, 6.0, 10.0]
    assert matrix["cafe_B"] == [12.0, 10.0, 15.0]


def test_missing_api_key_returns_none():
    participants = [{"latitude": 10.7769, "longitude": 106.7009}]
    cafes = [{"place_id": "cafe_A", "latitude": 10.7781, "longitude": 106.7023}]

    # Pass api_key="" directly
    matrix = DistanceMatrixService.get_travel_times(participants, cafes, api_key="")
    assert matrix is None


@patch("urllib.request.urlopen")
def test_google_api_failure_returns_none(mock_urlopen):
    mock_response = MagicMock()
    error_payload = {"status": "REQUEST_DENIED", "error_message": "The provided API key is invalid."}
    mock_response.read.return_value = json_to_bytes(error_payload)
    mock_urlopen.return_value.__enter__.return_value = mock_response

    participants = [{"latitude": 10.7769, "longitude": 106.7009}]
    cafes = [{"place_id": "cafe_A", "latitude": 10.7781, "longitude": 106.7023}]

    matrix = DistanceMatrixService.get_travel_times(participants, cafes, api_key="invalid_key")
    assert matrix is None


def json_to_bytes(obj):
    import json
    return json.dumps(obj).encode("utf-8")
