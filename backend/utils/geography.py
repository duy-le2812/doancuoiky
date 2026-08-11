import math
from typing import List, Tuple


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculates the great-circle distance between two GPS points on Earth using the Haversine formula.
    
    Args:
        lat1, lon1: Coordinates of first point in decimal degrees.
        lat2, lon2: Coordinates of second point in decimal degrees.
        
    Returns:
        Distance in kilometers (km).
    """
    # Earth's radius in kilometers
    R = 6371.0

    # Convert degrees to radians
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    # Haversine formula
    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))

    distance = R * c
    return distance


def calculate_centroid(points: List[Tuple[float, float]]) -> Tuple[float, float]:
    """
    Calculates the geographic center (centroid) as the average of latitudes and longitudes.
    
    Args:
        points: List of (latitude, longitude) tuples.
        
    Returns:
        Tuple of (center_lat, center_lon).
    """
    if not points:
        raise ValueError("Cannot calculate centroid of empty points list.")

    sum_lat = sum(p[0] for p in points)
    sum_lon = sum(p[1] for p in points)
    n = len(points)

    return (sum_lat / n, sum_lon / n)
