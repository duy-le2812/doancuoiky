from typing import List, Dict, Any, Optional
from backend.services.algorithms.base import AlgorithmStrategy, AlgorithmResult


class MinSumStrategy(AlgorithmStrategy):
    """
    Min-Sum Strategy: Candidate-Based Optimization.
    Selects candidate point (Centroid or Participant location) that minimizes total travel distance.
    """

    def calculate(
        self,
        participants: List[Dict[str, Any]],
        weights: Optional[Dict[int, float]] = None
    ) -> AlgorithmResult:
        n = len(participants)
        if n == 0:
            raise ValueError("Cannot calculate meeting point for empty participant list.")

        candidates = self._generate_candidate_pool(participants)

        best_candidate = None
        best_total_dist = float("inf")
        best_distances = []

        for candidate in candidates:
            distances = self._compute_participant_distances(candidate, participants)
            total_dist = sum(distances)

            if total_dist < best_total_dist:
                best_total_dist = total_dist
                best_candidate = candidate
                best_distances = distances

        avg_dist = best_total_dist / n if n > 0 else 0.0
        max_dist = max(best_distances) if best_distances else 0.0

        explanation = [
            "Min-Sum candidate-based optimization minimizes the overall total travel distance for all participants.",
            f"The total group travel distance is approximately {best_total_dist:.2f} km (average {avg_dist:.2f} km per participant).",
            f"The farthest participant is approximately {max_dist:.2f} km away from the meeting point."
        ]

        return AlgorithmResult(
            algorithm_name="MIN_SUM",
            meeting_point=best_candidate,
            participant_count=n,
            total_distance_km=best_total_dist,
            average_distance_km=avg_dist,
            max_distance_km=max_dist,
            explanation=explanation
        )
