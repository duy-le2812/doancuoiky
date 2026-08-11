import random
import string
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session as DbSession

logger = logging.getLogger("geomeet.session")

from backend.models.session import Session
from backend.repositories.session_repository import SessionRepository
from backend.repositories.participant_repository import ParticipantRepository
from backend.schemas.session import SessionResponse
from backend.schemas.participant import ParticipantResponse, ParticipantJoinRequest
from backend.schemas.algorithm import CalculateRequest, CalculateResponse, LocationPoint
from backend.schemas.cafe import CafeCandidate, CafeSearchResponse
from backend.services.algorithms import AlgorithmEngine
from backend.services.places_service import PlacesService
from backend.services.distance_service import DistanceMatrixService
from backend.services.mlp_service import MLPCafeScoringService
from backend.utils.geography import haversine_distance


class SessionService:
    """Service layer encapsulating Session & Participant business logic."""

    _cafe_cache: Dict[str, Tuple[datetime, CafeSearchResponse]] = {}

    @staticmethod
    def generate_unique_session_code(db: DbSession) -> str:
        """Generates random code format: GM-XXXXXX (6 alphanumeric chars)."""
        while True:
            random_chars = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            code = f"GM-{random_chars}"
            if not SessionRepository.get_by_code(db, code):
                return code

    @classmethod
    def create_session(cls, db: DbSession, host_id: int = 1, base_url: str = "http://localhost:8000") -> SessionResponse:
        """Creates new session with +2h expiration."""
        session_code = cls.generate_unique_session_code(db)
        expires_at = datetime.now() + timedelta(hours=2)
        
        session = SessionRepository.create_session(
            db=db,
            session_code=session_code,
            host_id=host_id,
            expires_at=expires_at
        )

        share_url = f"{base_url.rstrip('/')}/session/{session.session_code}"

        return SessionResponse(
            id=session.id,
            session_code=session.session_code,
            share_url=share_url,
            host_id=session.host_id,
            algorithm_mode=session.algorithm_mode,
            status=session.status,
            expires_at=session.expires_at,
            created_at=session.created_at
        )

    @staticmethod
    def get_valid_session(db: DbSession, session_code: str, base_url: str = "http://localhost:8000") -> SessionResponse:
        """Retrieves session by code, verifying it exists and is not expired."""
        session = SessionRepository.get_by_code(db, session_code)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        if session.expires_at and session.expires_at < datetime.now():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session has expired"
            )

        share_url = f"{base_url.rstrip('/')}/session/{session.session_code}"

        return SessionResponse(
            id=session.id,
            session_code=session.session_code,
            share_url=share_url,
            host_id=session.host_id,
            algorithm_mode=session.algorithm_mode,
            status=session.status,
            expires_at=session.expires_at,
            created_at=session.created_at
        )

    @classmethod
    def join_session(
        cls,
        db: DbSession,
        session_code: str,
        request: ParticipantJoinRequest
    ) -> ParticipantResponse:
        """Adds participant to session with nickname and GPS location."""
        # 1. Validate Session
        session = SessionRepository.get_by_code(db, session_code)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        if session.expires_at and session.expires_at < datetime.now():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session has expired"
            )

        # 2. Validate Nickname
        clean_nickname = request.nickname.strip()
        if not clean_nickname:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Nickname cannot be empty"
            )

        # 3. Check Duplicate Nickname
        existing = ParticipantRepository.get_by_session_and_nickname(db, session.id, clean_nickname)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Nickname '{clean_nickname}' is already taken in this session"
            )

        # 4. Save Participant
        participant = ParticipantRepository.create_participant(
            db=db,
            session_id=session.id,
            nickname=clean_nickname,
            latitude=request.latitude,
            longitude=request.longitude
        )

        return ParticipantResponse.model_validate(participant)

    @classmethod
    def get_participants(cls, db: DbSession, session_code: str) -> List[ParticipantResponse]:
        """Returns list of participants for session."""
        session = SessionRepository.get_by_code(db, session_code)
        if not session or (session.expires_at and session.expires_at < datetime.now()):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found or expired"
            )

        participants = ParticipantRepository.get_participants_by_session_id(db, session.id)
        return [ParticipantResponse.model_validate(p) for p in participants]

    @classmethod
    def calculate_meeting_point(
        cls,
        db: DbSession,
        session_code: str,
        request: CalculateRequest
    ) -> CalculateResponse:
        """Calculates optimal meeting point using Strategy Pattern."""
        # 1. Validate Session
        session = SessionRepository.get_by_code(db, session_code)
        if not session or (session.expires_at and session.expires_at < datetime.now()):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found or expired"
            )

        # 2. Retrieve Participants
        participants = ParticipantRepository.get_participants_by_session_id(db, session.id)
        if not participants:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot calculate meeting point with no participants"
            )

        # 3. Handle Single Participant Validation Case
        if len(participants) == 1:
            single_p = participants[0]
            return CalculateResponse(
                session_code=session.session_code,
                algorithm=request.algorithm_mode.upper(),
                meeting_point=LocationPoint(
                    latitude=round(single_p.latitude, 6),
                    longitude=round(single_p.longitude, 6)
                ),
                participant_count=1,
                total_distance_km=0.0,
                average_distance_km=0.0,
                max_distance_km=0.0,
                explanation=[
                    "Single participant in session. Meeting point set to participant's exact location."
                ]
            )

        # 4. Prepare Participant dicts & Weight map
        p_dicts = [
            {
                "id": p.id,
                "nickname": p.nickname,
                "latitude": p.latitude,
                "longitude": p.longitude
            }
            for p in participants
        ]

        weights_map = None
        if request.weights:
            weights_map = {item.participant_id: item.weight for item in request.weights}

        # 5. Execute Algorithm Engine
        try:
            result = AlgorithmEngine.run(
                mode=request.algorithm_mode,
                participants=p_dicts,
                weights=weights_map
            )
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )

        return CalculateResponse(
            session_code=session.session_code,
            algorithm=result.algorithm_name,
            meeting_point=LocationPoint(
                latitude=result.meeting_point[0],
                longitude=result.meeting_point[1]
            ),
            participant_count=result.participant_count,
            total_distance_km=result.total_distance_km,
            average_distance_km=result.average_distance_km,
            max_distance_km=result.max_distance_km,
            explanation=result.explanation
        )

    @classmethod
    def discover_cafes(
        cls,
        db: DbSession,
        session_code: str,
        algorithm_mode: str = "MIN_SUM"
    ) -> CafeSearchResponse:
        """Discovers real-world cafes around session meeting point using Adaptive Radius Search."""
        mode_upper = algorithm_mode.strip().upper()
        cache_key = f"{session_code}:{mode_upper}"

        # 1. Check 5-minute In-Memory Cache
        if cache_key in cls._cafe_cache:
            cached_time, cached_response = cls._cafe_cache[cache_key]
            if datetime.now() - cached_time < timedelta(minutes=5):
                return cached_response

        # 2. Calculate Meeting Point (verifies session, participant count >= 1)
        calc_req = CalculateRequest(algorithm_mode=mode_upper)
        calc_res = cls.calculate_meeting_point(db=db, session_code=session_code, request=calc_req)

        meeting_lat = calc_res.meeting_point.latitude
        meeting_lon = calc_res.meeting_point.longitude

        # 3. Perform Adaptive Radius Search
        try:
            raw_results, active_radius = PlacesService.adaptive_radius_search(
                latitude=meeting_lat,
                longitude=meeting_lon
            )
        except Exception as e:
            logger.error(f"Places discovery error: {e}")
            raw_results = []
            active_radius = 5000

        # 4. Filter, Normalize, Deduplicate, Compute Haversine Distances
        seen_place_ids = set()
        cafe_candidates: List[CafeCandidate] = []

        for item in raw_results:
            place_id = item.get("place_id")
            if not place_id or place_id in seen_place_ids:
                continue

            # Extract location
            location = item.get("geometry", {}).get("location", {})
            lat = location.get("lat")
            lng = location.get("lng")

            if lat is None or lng is None:
                continue

            seen_place_ids.add(place_id)

            # Calculate Haversine distance from meeting point in km
            dist_km = round(haversine_distance(meeting_lat, meeting_lon, float(lat), float(lng)), 4)

            # Build Google Maps URL if place_id exists
            gmaps_url = f"https://www.google.com/maps/place/?q=place_id:{place_id}"

            candidate = CafeCandidate(
                place_id=place_id,
                name=item.get("name", "Unknown Cafe"),
                latitude=round(float(lat), 6),
                longitude=round(float(lng), 6),
                rating=float(item["rating"]) if "rating" in item and item["rating"] is not None else None,
                review_count=int(item["user_ratings_total"]) if "user_ratings_total" in item and item["user_ratings_total"] is not None else None,
                price_level=int(item["price_level"]) if "price_level" in item and item["price_level"] is not None else None,
                address=item.get("vicinity") or item.get("formatted_address"),
                google_maps_url=gmaps_url,
                types=item.get("types", []),
                distance_from_meeting_point_km=dist_km
            )
            cafe_candidates.append(candidate)

        # 5. Sort by distance ascending & limit to 20 candidates
        cafe_candidates.sort(key=lambda c: c.distance_from_meeting_point_km)
        limited_cafes = cafe_candidates[:20]

        # 6. Distance Matrix Travel Time Analysis for TOP 10 Cafes
        if limited_cafes:
            top_10_cafes = limited_cafes[:10]

            session = SessionRepository.get_by_code(db, session_code)
            participants = ParticipantRepository.get_participants_by_session_id(db, session.id)
            p_dicts = [
                {"latitude": p.latitude, "longitude": p.longitude}
                for p in participants
            ]
            c_dicts = [
                {"place_id": c.place_id, "latitude": c.latitude, "longitude": c.longitude}
                for c in top_10_cafes
            ]

            matrix_result = DistanceMatrixService.get_travel_times(
                participants=p_dicts,
                cafes=c_dicts,
                mode="walking"
            )

            if matrix_result:
                for cafe in top_10_cafes:
                    times = matrix_result.get(cafe.place_id, [])
                    if times:
                        cafe.average_travel_time_minutes = round(sum(times) / len(times), 1)
                        cafe.max_travel_time_minutes = round(max(times), 1)
                        cafe.min_travel_time_minutes = round(min(times), 1)

            # 7. MLP Neural Network Match Scoring & DESC Ranking (scores all candidates up to 20)
            try:
                scored_cafes = MLPCafeScoringService.score_cafes(limited_cafes)
            except Exception as e:
                logger.error(f"MLP Cafe Scoring error: {e}")
                scored_cafes = limited_cafes
                for cafe in scored_cafes:
                    cafe.match_score = None
                scored_cafes.sort(key=lambda c: c.distance_from_meeting_point_km)

            # 8. Task 010 Final Recommendation: Slice to Top 10 Final Cafes & Assign Recommendation Rank (1..N)
            final_cafes = scored_cafes[:10]
            for idx, cafe in enumerate(final_cafes):
                cafe.recommendation_rank = idx + 1
        else:
            final_cafes = []

        # 9. Build Response
        message = None
        if not final_cafes:
            radius_km = active_radius // 1000 if active_radius >= 1000 else active_radius
            message = f"No cafes found within {radius_km} km of the meeting point."

        response = CafeSearchResponse(
            session_code=session_code,
            algorithm=mode_upper,
            meeting_point=calc_res.meeting_point,
            search_radius_meters=active_radius,
            cafes=final_cafes,
            message=message
        )

        # 8. Store in Cache
        cls._cafe_cache[cache_key] = (datetime.now(), response)

        return response
