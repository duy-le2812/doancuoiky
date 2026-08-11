import pytest
from backend.utils.geography import haversine_distance, calculate_centroid
from backend.services.algorithms import AlgorithmEngine
from backend.services.algorithms.min_sum import MinSumStrategy
from backend.services.algorithms.min_max import MinMaxStrategy
from backend.services.algorithms.weighted import WeightedStrategy


def test_haversine_distance_same_point():
    lat, lon = 21.0285, 105.8542
    dist = haversine_distance(lat, lon, lat, lon)
    assert dist == 0.0, f"Expected 0.0 for identical coordinates, got {dist}"


def test_haversine_distance_hanoi_points():
    # Hoan Kiem Lake to Ba Dinh Square (~1.15 km)
    lat1, lon1 = 21.0285, 105.8542
    lat2, lon2 = 21.0333, 105.8444
    dist = haversine_distance(lat1, lon1, lat2, lon2)
    assert 0.8 < dist < 1.5, f"Expected distance around 1.15 km, got {dist}"


def test_haversine_distance_symmetry():
    p1 = (10.7769, 106.7009)
    p2 = (10.7800, 106.6950)
    dist1 = haversine_distance(p1[0], p1[1], p2[0], p2[1])
    dist2 = haversine_distance(p2[0], p2[1], p1[0], p1[1])
    assert pytest.approx(dist1, rel=1e-6) == dist2


def test_calculate_centroid():
    points = [
        (21.0285, 105.8542),
        (21.0300, 105.8500),
        (21.0250, 105.8600)
    ]
    center_lat, center_lon = calculate_centroid(points)
    expected_lat = (21.0285 + 21.0300 + 21.0250) / 3.0
    expected_lon = (105.8542 + 105.8500 + 105.8600) / 3.0

    assert pytest.approx(center_lat, rel=1e-5) == expected_lat
    assert pytest.approx(center_lon, rel=1e-5) == expected_lon


def test_min_sum_strategy():
    participants = [
        {"id": 1, "nickname": "Alice", "latitude": 21.0285, "longitude": 105.8542},
        {"id": 2, "nickname": "Bob", "latitude": 21.0300, "longitude": 105.8500},
        {"id": 3, "nickname": "Charlie", "latitude": 21.0250, "longitude": 105.8600}
    ]
    strategy = MinSumStrategy()
    result = strategy.calculate(participants)

    assert result.algorithm_name == "MIN_SUM"
    assert result.participant_count == 3
    assert result.total_distance_km > 0
    assert result.average_distance_km > 0
    assert result.max_distance_km > 0
    assert len(result.explanation) == 3


def test_min_max_strategy():
    participants = [
        {"id": 1, "nickname": "Alice", "latitude": 21.0285, "longitude": 105.8542},
        {"id": 2, "nickname": "Bob", "latitude": 21.0300, "longitude": 105.8500},
        {"id": 3, "nickname": "Charlie", "latitude": 21.0250, "longitude": 105.8600}
    ]
    strategy = MinMaxStrategy()
    result = strategy.calculate(participants)

    assert result.algorithm_name == "MIN_MAX"
    assert result.participant_count == 3
    assert result.max_distance_km <= result.total_distance_km
    assert len(result.explanation) == 3


def test_weighted_strategy_equals_min_sum_when_equal_weights():
    participants = [
        {"id": 1, "nickname": "Alice", "latitude": 21.0285, "longitude": 105.8542},
        {"id": 2, "nickname": "Bob", "latitude": 21.0300, "longitude": 105.8500},
        {"id": 3, "nickname": "Charlie", "latitude": 21.0250, "longitude": 105.8600}
    ]

    min_sum_res = MinSumStrategy().calculate(participants)
    weighted_res = WeightedStrategy().calculate(participants, weights={1: 1.0, 2: 1.0, 3: 1.0})

    # Verify meeting_point AND all metrics (total_distance_km, average_distance_km, max_distance_km, participant_count)
    assert weighted_res.meeting_point == min_sum_res.meeting_point
    assert weighted_res.total_distance_km == min_sum_res.total_distance_km
    assert weighted_res.average_distance_km == min_sum_res.average_distance_km
    assert weighted_res.max_distance_km == min_sum_res.max_distance_km
    assert weighted_res.participant_count == min_sum_res.participant_count


def test_algorithm_engine_factory():
    participants = [
        {"id": 1, "nickname": "Alice", "latitude": 10.7769, "longitude": 106.7009},
        {"id": 2, "nickname": "Bob", "latitude": 10.7800, "longitude": 106.6950}
    ]

    res_sum = AlgorithmEngine.run("MIN_SUM", participants)
    assert res_sum.algorithm_name == "MIN_SUM"

    res_max = AlgorithmEngine.run("MIN_MAX", participants)
    assert res_max.algorithm_name == "MIN_MAX"

    res_weighted = AlgorithmEngine.run("WEIGHTED", participants)
    assert res_weighted.algorithm_name == "WEIGHTED"

    with pytest.raises(ValueError):
        AlgorithmEngine.run("INVALID_MODE", participants)
