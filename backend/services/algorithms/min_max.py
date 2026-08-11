from typing import List, Dict, Any, Optional
from backend.services.algorithms.base import AlgorithmStrategy, AlgorithmResult


class MinMaxStrategy(AlgorithmStrategy):
    """
    Min-Max Strategy: Candidate-Based Optimization.
    Selects candidate point (Centroid or Participant location) that minimizes maximum travel distance for fairness.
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
        best_max_dist = float("inf")
        best_total_dist = float("inf")
        best_distances = []

        for candidate in candidates:
            distances = self._compute_participant_distances(candidate, participants)
            max_dist = max(distances) if distances else 0.0
            total_dist = sum(distances)

            # Minimize max_dist, with total_dist as tie-breaker
            if max_dist < best_max_dist or (math_is_close(max_dist, best_max_dist) and total_dist < best_total_dist):
                best_max_dist = max_dist
                best_total_dist = total_dist
                best_candidate = candidate
                best_distances = distances

        avg_dist = best_total_dist / n if n > 0 else 0.0

        explanation = [
            "Min-Max candidate-based optimization minimizes the maximum distance that any single participant must travel.",
            f"The maximum distance for the farthest participant is approximately {best_max_dist:.2f} km.",
            f"Average travel distance across all {n} participants is {avg_dist:.2f} km."
        ]

        return AlgorithmResult(
            algorithm_name="MIN_MAX",
            meeting_point=best_candidate,
            participant_count=n,
            total_distance_km=best_total_dist,
            average_distance_km=avg_dist,
            max_distance_km=best_max_dist,
            explanation=explanation
        )


def math_is_close(a: float, b: float, rel_tol: float = 1e-9) -> bool:
    return abs(a - b) <= rel_tol
