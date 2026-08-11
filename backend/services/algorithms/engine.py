from typing import List, Dict, Any, Optional
from backend.services.algorithms.base import AlgorithmStrategy, AlgorithmResult
from backend.services.algorithms.min_sum import MinSumStrategy
from backend.services.algorithms.min_max import MinMaxStrategy
from backend.services.algorithms.weighted import WeightedStrategy


class AlgorithmEngine:
    """
    Factory & Execution Engine for GeoMeet algorithm strategies.
    Dispatches calculation to MinSumStrategy, MinMaxStrategy, or WeightedStrategy.
    """

    _strategies: Dict[str, AlgorithmStrategy] = {
        "MIN_SUM": MinSumStrategy(),
        "MIN_MAX": MinMaxStrategy(),
        "WEIGHTED": WeightedStrategy()
    }

    @classmethod
    def run(
        cls,
        mode: str,
        participants: List[Dict[str, Any]],
        weights: Optional[Dict[int, float]] = None
    ) -> AlgorithmResult:
        """
        Executes the algorithm strategy matching the requested mode.
        
        Args:
            mode: Mode string ('MIN_SUM', 'MIN_MAX', 'WEIGHTED').
            participants: List of participant dicts.
            weights: Optional participant ID to weight mapping.
            
        Returns:
            AlgorithmResult containing meeting point and metrics.
        """
        mode_upper = mode.strip().upper()
        strategy = cls._strategies.get(mode_upper)

        if not strategy:
            valid_modes = ", ".join(list(cls._strategies.keys()))
            raise ValueError(f"Unsupported algorithm mode '{mode}'. Valid modes: {valid_modes}")

        return strategy.calculate(participants=participants, weights=weights)
