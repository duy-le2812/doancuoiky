import sys
import os
from datetime import datetime, timedelta

# Ensure root workspace is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.database.database import SessionLocal, engine
from backend.database.base import Base
from backend.models import User, Session, Participant, MeetingResult, FavoriteCafe, SearchHistory


def seed_database():
    """Seed minimal test data: 1 User, 1 Session, 3 Participants."""
    # Ensure tables exist (or migrated via Alembic)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # Clear existing test data cleanly for repeatable seed runs
        db.query(Participant).delete()
        db.query(MeetingResult).delete()
        db.query(SearchHistory).delete()
        db.query(FavoriteCafe).delete()
        db.query(Session).delete()
        db.query(User).delete()
        db.commit()

        # 1. Seed 1 User (Host)
        host_user = User(
            username="host_user",
            email="host@geomeet.com",
            password_hash="$2b$12$eImiTXuWVxfM37uY4JANjO5E/T3h2bH6S5X1.qQ1Z9X7Z5.Q1Z9X7"
        )
        db.add(host_user)
        db.commit()
        db.refresh(host_user)

        # 2. Seed 1 Session
        test_session = Session(
            session_code="GM-8888",
            host_id=host_user.id,
            algorithm_mode="centroid",
            status="collecting_locations",
            expires_at=datetime.now() + timedelta(hours=2)
        )
        db.add(test_session)
        db.commit()
        db.refresh(test_session)

        # 3. Seed 3 Participants
        participants = [
            Participant(session_id=test_session.id, nickname="Alice", latitude=10.7769, longitude=106.7009),
            Participant(session_id=test_session.id, nickname="Bob", latitude=10.7800, longitude=106.6950),
            Participant(session_id=test_session.id, nickname="Charlie", latitude=10.7700, longitude=106.7050),
        ]
        db.add_all(participants)
        db.commit()

        print("========================================")
        print("Database initialized successfully.")
        print("SQLite connected.")
        print("Tables created & Seed data inserted.")
        print("========================================")
        print(f"[Seed User]: ID={host_user.id}, Username={host_user.username}, Email={host_user.email}")
        print(f"[Seed Session]: ID={test_session.id}, Code={test_session.session_code}, HostID={test_session.host_id}")
        print(f"[Seed Participants]: Count={len(participants)}")
        for p in participants:
            print(f" - Participant: ID={p.id}, Nickname={p.nickname}, Lat={p.latitude}, Lng={p.longitude}")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise e
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
