from typing import Generator
from sqlalchemy.orm import Session
from backend.database.database import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
