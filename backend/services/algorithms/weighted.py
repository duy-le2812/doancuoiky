from typing import List, Dict, Any, Optional
from backend.services.algorithms.base import AlgorithmStrategy, AlgorithmResult


class WeightedStrategy(AlgorithmStrategy):
    """
    Weighted Strategy: Candidate-Based Optimization.
    Selects candidate point minimizing weighted sum of travel distances: sum(weight_i * distance_i).
    Defaults participant weights to 1.0 if not specified.
    """

    def calculate(
        self,
        participants: List[Dict[str, Any]],
        weights: Optional[Dict[int, float]] = None
    ) -> AlgorithmResult:
        n = len(participants)
        if n == 0:
            raise ValueError("Cannot calculate meeting point for empty participant list.")

        weights_map = weights or {}
        # Ensure every participant has a weight (default = 1.0)
        weight_list = [weights_map.get(p["id"], 1.0) for p in participants]

        candidates = self._generate_candidate_pool(participants)

        best_candidate = None
        best_weighted_sum = float("inf")
        best_distances = []
        best_total_dist = float("inf")

        for candidate in candidates:
            distances = self._compute_participant_distances(candidate, participants)
            weighted_sum = sum(w * d for w, d in zip(weight_list, distances))
            total_dist = sum(distances)

            if weighted_sum < best_weighted_sum:
                best_weighted_sum = weighted_sum
                best_total_dist = total_dist
                best_candidate = candidate
                best_distances = distances

        avg_dist = best_total_dist / n if n > 0 else 0.0
        max_dist = max(best_distances) if best_distances else 0.0

        is_custom_weights = any(w != 1.0 for w in weight_list)
        if is_custom_weights:
            exp_header = "Weighted candidate-based optimization minimizes travel distance weighted by participant priorities."
        else:
            exp_header = "Weighted candidate-based optimization (default weights 1.0) minimizes total travel distance."

        explanation = [
            exp_header,
            f"The unweighted total group travel distance is approximately {best_total_dist:.2f} km (average {avg_dist:.2f} km per participant).",
            f"The farthest participant is approximately {max_dist:.2f} km away from the meeting point."
        ]

        return AlgorithmResult(
            algorithm_name="WEIGHTED",
            meeting_point=best_candidate,
            participant_count=n,
            total_distance_km=best_total_dist,
            average_distance_km=avg_dist,
            max_distance_km=max_dist,
            explanation=explanation
        )
