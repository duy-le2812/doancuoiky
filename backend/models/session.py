from datetime import datetime
from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import String, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.database.base import Base

if TYPE_CHECKING:
    from backend.models.user import User
    from backend.models.participant import Participant
    from backend.models.meeting_result import MeetingResult
    from backend.models.search_history import SearchHistory


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    session_code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    host_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    algorithm_mode: Mapped[str] = mapped_column(String(50), default="centroid")
    status: Mapped[str] = mapped_column(String(30), default="waiting")  # waiting, collecting_locations, processing, completed, expired
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Bidirectional Relationships
    host: Mapped["User"] = relationship("User", back_populates="sessions")
    participants: Mapped[List["Participant"]] = relationship("Participant", back_populates="session", cascade="all, delete-orphan")
    meeting_results: Mapped[List["MeetingResult"]] = relationship("MeetingResult", back_populates="session", cascade="all, delete-orphan")
    search_histories: Mapped[List["SearchHistory"]] = relationship("SearchHistory", back_populates="session", cascade="all, delete-orphan")
