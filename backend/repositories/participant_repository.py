from typing import List, Optional
from sqlalchemy.orm import Session as DbSession
from backend.models.participant import Participant
from backend.repositories.base_repository import BaseRepository


class ParticipantRepository(BaseRepository):
    """Repository for Participant data access."""

    @staticmethod
    def create_participant(
        db: DbSession,
        session_id: int,
        nickname: str,
        latitude: float,
        longitude: float
    ) -> Participant:
        participant = Participant(
            session_id=session_id,
            nickname=nickname,
            latitude=latitude,
            longitude=longitude
        )
        db.add(participant)
        db.commit()
        db.refresh(participant)
        return participant

    @staticmethod
    def get_by_session_and_nickname(db: DbSession, session_id: int, nickname: str) -> Optional[Participant]:
        return db.query(Participant).filter(
            Participant.session_id == session_id,
            Participant.nickname == nickname
        ).first()

    @staticmethod
    def get_participants_by_session_id(db: DbSession, session_id: int) -> List[Participant]:
        return db.query(Participant).filter(Participant.session_id == session_id).all()
