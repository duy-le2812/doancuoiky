from typing import List
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session as DbSession

from backend.database.session import get_db
from backend.schemas.session import SessionCreateRequest, SessionResponse
from backend.schemas.participant import ParticipantJoinRequest, ParticipantResponse
from backend.schemas.algorithm import CalculateRequest, CalculateResponse
from backend.schemas.cafe import CafeSearchResponse
from backend.services.session_service import SessionService

router = APIRouter(prefix="/api/session", tags=["Session"])


@router.post("/create", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    request_data: SessionCreateRequest = SessionCreateRequest(),
    req: Request = None,
    db: DbSession = Depends(get_db)
):
    """Host creates a new meeting session."""
    base_url = str(req.base_url) if req else "http://localhost:8000"
    return SessionService.create_session(db=db, host_id=request_data.host_id, base_url=base_url)


@router.get("/{code}", response_model=SessionResponse)
def get_session(
    code: str,
    req: Request = None,
    db: DbSession = Depends(get_db)
):
    """Retrieves session details by session code."""
    base_url = str(req.base_url) if req else "http://localhost:8000"
    return SessionService.get_valid_session(db=db, session_code=code, base_url=base_url)


@router.post("/{code}/join", response_model=ParticipantResponse, status_code=status.HTTP_201_CREATED)
def join_session(
    code: str,
    participant_data: ParticipantJoinRequest,
    db: DbSession = Depends(get_db)
):
    """Participant joins session with nickname and GPS location."""
    return SessionService.join_session(db=db, session_code=code, request=participant_data)


@router.get("/{code}/participants", response_model=List[ParticipantResponse])
def get_participants(
    code: str,
    db: DbSession = Depends(get_db)
):
    """Retrieves all joined participants for a session."""
    return SessionService.get_participants(db=db, session_code=code)


@router.post("/{code}/calculate", response_model=CalculateResponse)
def calculate_meeting_point(
    code: str,
    calc_request: CalculateRequest = CalculateRequest(),
    db: DbSession = Depends(get_db)
):
    """Calculates optimal meeting point for session participants using Strategy Pattern."""
    return SessionService.calculate_meeting_point(db=db, session_code=code, request=calc_request)


@router.get("/{code}/cafes", response_model=CafeSearchResponse)
def discover_cafes(
    code: str,
    algorithm_mode: str = "MIN_SUM",
    db: DbSession = Depends(get_db)
):
    """Discovers real-world cafe recommendations surrounding optimal session meeting point."""
    return SessionService.discover_cafes(db=db, session_code=code, algorithm_mode=algorithm_mode)


