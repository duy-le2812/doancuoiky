import os
import joblib
import logging
import numpy as np
from typing import Tuple
from sklearn.preprocessing import StandardScaler
from sklearn.neural_network import MLPRegressor

logger = logging.getLogger("geomeet.mlp_model")


class GeoMeetMLPModel:
    """
    MLP Model Infrastructure for GeoMeet Cafe Match Scoring.
    
    Uses a 6-feature input vector:
    [distance_km, rating, review_count, price_level, avg_travel_time_min, max_travel_time_min]
    
    NOTE ON DATASET:
    Since GeoMeet does not yet have a labeled real user cafe preference dataset,
    this model is trained on a deterministic synthetic bootstrap dataset generated via an explicit heuristic function.
    This serves as the MLP infrastructure baseline and will be replaced when real user preference data is collected.
    """

    MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models")
    MODEL_PATH = os.path.join(MODEL_DIR, "cafe_mlp.joblib")

    def __init__(self):
        self.scaler: StandardScaler = StandardScaler()
        self.regressor: MLPRegressor = MLPRegressor(
            hidden_layer_sizes=(16, 8),
            activation="relu",
            solver="adam",
            random_state=42,
            max_iter=1000
        )
        self.is_fitted: bool = False

    @classmethod
    def generate_synthetic_bootstrap_data(cls, num_samples: int = 1000) -> Tuple[np.ndarray, np.ndarray]:
        """
        Generates a deterministic synthetic dataset for bootstrap model training.
        """
        rng = np.random.RandomState(42)

        distances = rng.uniform(0.1, 5.0, num_samples)
        ratings = rng.uniform(1.0, 5.0, num_samples)
        reviews = rng.exponential(scale=200, size=num_samples)
        reviews = np.clip(reviews, 0, 5000)
        prices = rng.choice([0, 1, 2, 3, 4], size=num_samples, p=[0.1, 0.4, 0.3, 0.15, 0.05])
        avg_times = distances * rng.uniform(12.0, 18.0, num_samples) + rng.uniform(1.0, 5.0, num_samples)
        max_times = avg_times * rng.uniform(1.1, 1.6, num_samples)

        X = np.column_stack([distances, ratings, reviews, prices, avg_times, max_times])

        # Explicit heuristic scoring target y
        norm_dist = np.clip(distances / 5.0, 0.0, 1.0)
        norm_rating = np.clip(ratings / 5.0, 0.0, 1.0)
        norm_reviews = np.clip(np.log1p(reviews) / np.log1p(5000), 0.0, 1.0)
        norm_price = np.clip(prices / 4.0, 0.0, 1.0)
        norm_avg_time = np.clip(avg_times / 60.0, 0.0, 1.0)
        norm_max_time = np.clip(max_times / 90.0, 0.0, 1.0)

        y = (
            0.30 * (1.0 - norm_dist) +
            0.25 * norm_rating +
            0.15 * norm_reviews -
            0.05 * norm_price +
            0.15 * (1.0 - norm_avg_time) +
            0.10 * (1.0 - norm_max_time)
        )

        return X, y

    def train_bootstrap_model(self):
        """Fits scaler and MLPRegressor on synthetic bootstrap dataset and persists model."""
        X, y = self.generate_synthetic_bootstrap_data(num_samples=1000)
        X_scaled = self.scaler.fit_transform(X)
        self.regressor.fit(X_scaled, y)
        self.is_fitted = True

        try:
            os.makedirs(self.MODEL_DIR, exist_ok=True)
            joblib.dump({"scaler": self.scaler, "regressor": self.regressor}, self.MODEL_PATH)
            logger.info(f"Persisted MLP model to {self.MODEL_PATH}")
        except Exception as e:
            logger.warning(f"Could not persist model binary to disk: {e}")

    def load_or_train(self):
        """Loads model from disk if available; otherwise trains bootstrap baseline."""
        if os.path.exists(self.MODEL_PATH):
            try:
                saved = joblib.load(self.MODEL_PATH)
                self.scaler = saved["scaler"]
                self.regressor = saved["regressor"]
                self.is_fitted = True
                logger.info(f"Loaded existing MLP model from {self.MODEL_PATH}")
                return
            except Exception as e:
                logger.warning(f"Failed to load model from {self.MODEL_PATH}, retraining bootstrap model: {e}")

        self.train_bootstrap_model()

    def predict_raw(self, X: np.ndarray) -> np.ndarray:
        """Predicts raw neural network output scores for input feature matrix X."""
        if not self.is_fitted:
            self.load_or_train()
        X_scaled = self.scaler.transform(X)
        return self.regressor.predict(X_scaled)
