from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Tuple
from backend.utils.geography import haversine_distance, calculate_centroid


class AlgorithmResult:
    """Encapsulates the calculation output and Explainable AI (XAI) details."""

    def __init__(
        self,
        algorithm_name: str,
        meeting_point: Tuple[float, float],
        participant_count: int,
        total_distance_km: float,
        average_distance_km: float,
        max_distance_km: float,
        explanation: List[str]
    ):
        self.algorithm_name = algorithm_name
        self.meeting_point = (round(meeting_point[0], 6), round(meeting_point[1], 6))
        self.participant_count = participant_count
        self.total_distance_km = round(total_distance_km, 4)
        self.average_distance_km = round(average_distance_km, 4)
        self.max_distance_km = round(max_distance_km, 4)
        self.explanation = explanation


class AlgorithmStrategy(ABC):
    """Abstract Strategy interface for meeting point selection algorithms."""

    @abstractmethod
    def calculate(
        self,
        participants: List[Dict[str, Any]],
        weights: Optional[Dict[int, float]] = None
    ) -> AlgorithmResult:
        """
        Calculates the optimal meeting point for a list of participants.
        
        Args:
            participants: List of dicts with 'id', 'nickname', 'latitude', 'longitude'.
            weights: Optional mapping of participant_id -> weight factor.
            
        Returns:
            AlgorithmResult containing meeting point coordinates, distance metrics, and explanation.
        """
        pass

    @staticmethod
    def _generate_candidate_pool(participants: List[Dict[str, Any]]) -> List[Tuple[float, float]]:
        """
        Generates candidate-based optimization pool:
        Includes the Geographic Center (Centroid) + All Participant GPS locations.
        """
        pts = [(p["latitude"], p["longitude"]) for p in participants]
        centroid = calculate_centroid(pts)

        candidates = [centroid]
        for lat, lon in pts:
            if (lat, lon) not in candidates:
                candidates.append((lat, lon))

        return candidates

    @staticmethod
    def _compute_participant_distances(
        candidate: Tuple[float, float],
        participants: List[Dict[str, Any]]
    ) -> List[float]:
        """Calculates Haversine distance from candidate to each participant in km."""
        c_lat, c_lon = candidate
        return [
            haversine_distance(c_lat, c_lon, p["latitude"], p["longitude"])
            for p in participants
        ]
