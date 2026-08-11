from datetime import datetime
from typing import Optional, TYPE_CHECKING
from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.database.base import Base

if TYPE_CHECKING:
    from backend.models.user import User
    from backend.models.session import Session


class SearchHistory(Base):
    __tablename__ = "search_history"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    session_id: Mapped[Optional[int]] = mapped_column(ForeignKey("sessions.id"), nullable=True)
    searched_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Bidirectional Relationships
    user: Mapped["User"] = relationship("User", back_populates="search_histories")
    session: Mapped[Optional["Session"]] = relationship("Session", back_populates="search_histories")
