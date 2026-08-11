import logging
import numpy as np
from typing import List
from backend.schemas.cafe import CafeCandidate
from backend.services.mlp_model import GeoMeetMLPModel

logger = logging.getLogger("geomeet.mlp_service")


class MLPCafeScoringService:
    """Service encapsulating MLP neural network scoring, feature extraction, imputation, and normalization."""

    _model_instance = GeoMeetMLPModel()

    @classmethod
    def extract_features(cls, cafes: List[CafeCandidate]) -> np.ndarray:
        """
        Extracts 6 features for each cafe candidate:
        [distance_km, rating, review_count, price_level, avg_travel_time_min, max_travel_time_min]
        
        Handles missing values safely via defined imputation rules.
        """
        # Calculate neutral candidate pool fallbacks for missing travel times
        valid_avg_times = [c.average_travel_time_minutes for c in cafes if c.average_travel_time_minutes is not None]
        valid_max_times = [c.max_travel_time_minutes for c in cafes if c.max_travel_time_minutes is not None]

        pool_avg_fallback = float(np.mean(valid_avg_times)) if valid_avg_times else 15.0
        pool_max_fallback = float(np.mean(valid_max_times)) if valid_max_times else 20.0

        feature_rows = []
        for c in cafes:
            dist = float(c.distance_from_meeting_point_km)
            rating = float(c.rating) if c.rating is not None else 0.0
            reviews = float(c.review_count) if c.review_count is not None else 0.0
            price = float(c.price_level) if c.price_level is not None else 0.0

            avg_time = float(c.average_travel_time_minutes) if c.average_travel_time_minutes is not None else pool_avg_fallback
            max_time = float(c.max_travel_time_minutes) if c.max_travel_time_minutes is not None else pool_max_fallback

            feature_rows.append([dist, rating, reviews, price, avg_time, max_time])

        return np.array(feature_rows, dtype=np.float64)

    @classmethod
    def score_cafes(cls, cafes: List[CafeCandidate]) -> List[CafeCandidate]:
        """
        Scores all cafe candidates using MLP neural network and returns candidates ranked by match_score DESC.
        
        If scoring fails, logs warning and returns original list with match_score=None without crashing.
        """
        if not cafes:
            return cafes

        try:
            # 1. Extract 6-feature matrix (N x 6)
            X = cls.extract_features(cafes)

            # 2. Predict raw scores using MLPRegressor
            raw_scores = cls._model_instance.predict_raw(X)

            # 3. Handle single cafe candidate case
            if len(cafes) == 1:
                cafes[0].match_score = 50.0
                return cafes

            # 4. Min-Max Normalization to 0–100 range
            s_min = float(np.min(raw_scores))
            s_max = float(np.max(raw_scores))

            if np.isclose(s_min, s_max):
                # All candidates received identical raw scores -> return 50.0 to prevent division by zero
                for cafe in cafes:
                    cafe.match_score = 50.0
            else:
                for idx, cafe in enumerate(cafes):
                    norm_score = 100.0 * (raw_scores[idx] - s_min) / (s_max - s_min)
                    bounded_score = max(0.0, min(100.0, norm_score))
                    cafe.match_score = round(bounded_score, 1)

            # 5. Rank cafes by match_score DESCENDING
            cafes.sort(key=lambda c: (c.match_score if c.match_score is not None else -1.0), reverse=True)
            return cafes

        except Exception as e:
            logger.warning(f"MLP scoring failed: {e}. Falling back to Haversine distance ordering.")
            # Ensure match_score remains None and keep Haversine distance ascending order
            for c in cafes:
                c.match_score = None
            cafes.sort(key=lambda c: c.distance_from_meeting_point_km)
            return cafes
