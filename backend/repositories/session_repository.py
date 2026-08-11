from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session as DbSession
from backend.models.session import Session
from backend.repositories.base_repository import BaseRepository


class SessionRepository(BaseRepository):
    """Repository for Session data access."""

    @staticmethod
    def create_session(db: DbSession, session_code: str, host_id: int, expires_at: datetime) -> Session:
        new_session = Session(
            session_code=session_code,
            host_id=host_id,
            algorithm_mode="centroid",
            status="waiting",
            expires_at=expires_at
        )
        db.add(new_session)
        db.commit()
        db.refresh(new_session)
        return new_session

    @staticmethod
    def get_by_code(db: DbSession, session_code: str) -> Optional[Session]:
        return db.query(Session).filter(Session.session_code == session_code).first()
