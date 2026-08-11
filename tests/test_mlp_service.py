import pytest
import numpy as np
from backend.schemas.cafe import CafeCandidate
from backend.services.mlp_service import MLPCafeScoringService
from backend.services.mlp_model import GeoMeetMLPModel


def create_sample_cafe(
    place_id: str,
    distance: float,
    rating=None,
    reviews=None,
    price=None,
    avg_time=None,
    max_time=None
) -> CafeCandidate:
    return CafeCandidate(
        place_id=place_id,
        name=f"Cafe {place_id}",
        latitude=10.7769,
        longitude=106.7009,
        rating=rating,
        review_count=reviews,
        price_level=price,
        distance_from_meeting_point_km=distance,
        average_travel_time_minutes=avg_time,
        max_travel_time_minutes=max_time
    )


def test_mlp_model_initialization():
    model = GeoMeetMLPModel()
    assert model.scaler is not None
    assert model.regressor is not None


def test_feature_extraction_matrix_shape():
    cafes = [
        create_sample_cafe("c1", 0.5, 4.5, 100, 2, 10.0, 15.0),
        create_sample_cafe("c2", 1.2, 4.0, 50, 1, 15.0, 20.0)
    ]

    features = MLPCafeScoringService.extract_features(cafes)
    assert isinstance(features, np.ndarray)
    assert features.shape == (2, 6)
    assert features[0][0] == 0.5
    assert features[0][1] == 4.5


def test_missing_travel_time_imputation():
    cafes = [
        create_sample_cafe("c1", 0.5, 4.5, 100, 2, 10.0, 15.0),
        create_sample_cafe("c2", 1.2, 4.0, 50, 1, None, None)  # Missing travel times
    ]

    features = MLPCafeScoringService.extract_features(cafes)
    # Missing travel time in c2 should take c1's valid travel times (10.0 and 15.0)
    assert features[1][4] == 10.0
    assert features[1][5] == 15.0


def test_missing_rating_review_price_imputation():
    cafes = [
        create_sample_cafe("c1", 0.5, None, None, None, 10.0, 15.0)
    ]

    features = MLPCafeScoringService.extract_features(cafes)
    assert features[0][1] == 0.0  # rating
    assert features[0][2] == 0.0  # review_count
    assert features[0][3] == 0.0  # price_level


def test_score_bounded_between_0_and_100():
    cafes = [
        create_sample_cafe("c1", 0.2, 4.8, 500, 2, 5.0, 8.0),
        create_sample_cafe("c2", 3.5, 3.2, 10, 1, 30.0, 45.0),
        create_sample_cafe("c3", 1.0, 4.2, 150, 2, 12.0, 18.0)
    ]

    scored = MLPCafeScoringService.score_cafes(cafes)

    for c in scored:
        assert c.match_score is not None
        assert 0.0 <= c.match_score <= 100.0


def test_single_cafe_handling():
    cafes = [create_sample_cafe("c1", 0.5, 4.5, 100, 2, 10.0, 15.0)]
    scored = MLPCafeScoringService.score_cafes(cafes)

    assert len(scored) == 1
    assert scored[0].match_score == 50.0


def test_score_rounded_to_one_decimal_place():
    cafes = [
        create_sample_cafe("c1", 0.3, 4.7, 300, 2, 8.0, 12.0),
        create_sample_cafe("c2", 2.0, 3.8, 40, 1, 25.0, 35.0)
    ]

    scored = MLPCafeScoringService.score_cafes(cafes)

    for c in scored:
        # Verify decimal precision <= 1
        s_str = str(c.match_score)
        if "." in s_str:
            decimals = len(s_str.split(".")[1])
            assert decimals <= 1


def test_ranking_order_descending():
    cafes = [
        create_sample_cafe("c1", 3.0, 2.0, 5, 1, 35.0, 50.0),    # Poor candidate
        create_sample_cafe("c2", 0.2, 4.9, 800, 2, 4.0, 6.0)     # Excellent candidate
    ]

    scored = MLPCafeScoringService.score_cafes(cafes)

    assert len(scored) == 2
    assert scored[0].place_id == "c2"  # c2 should rank higher
    assert scored[0].match_score >= scored[1].match_score
