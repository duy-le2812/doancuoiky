from datetime import datetime
from typing import List, TYPE_CHECKING
from sqlalchemy import String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.database.base import Base

if TYPE_CHECKING:
    from backend.models.session import Session
    from backend.models.favorite_cafe import FavoriteCafe
    from backend.models.search_history import SearchHistory


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    # Bidirectional Relationships
    sessions: Mapped[List["Session"]] = relationship("Session", back_populates="host", cascade="all, delete-orphan")
    favorite_cafes: Mapped[List["FavoriteCafe"]] = relationship("FavoriteCafe", back_populates="user", cascade="all, delete-orphan")
    search_histories: Mapped[List["SearchHistory"]] = relationship("SearchHistory", back_populates="user", cascade="all, delete-orphan")
