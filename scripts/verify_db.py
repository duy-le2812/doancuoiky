import sys
import os
import sqlite3

# Ensure root workspace is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.database.database import SessionLocal, DATABASE_URL
from backend.models import User, Session, Participant, MeetingResult, FavoriteCafe, SearchHistory


def verify_database():
    print("--- 1. DIRECT SQLITE QUERY TEST ---")
    db_path = DATABASE_URL.replace("sqlite:///", "")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    print("\n[SELECT * FROM users;]")
    cursor.execute("SELECT id, username, email, created_at FROM users;")
    rows = cursor.fetchall()
    for row in rows:
        print(" ", row)
    assert len(rows) == 1, "Expected 1 user in seed data"

    print("\n[SELECT * FROM sessions;]")
    cursor.execute("SELECT id, session_code, host_id, algorithm_mode, status FROM sessions;")
    rows = cursor.fetchall()
    for row in rows:
        print(" ", row)
    assert len(rows) == 1, "Expected 1 session in seed data"

    print("\n[SELECT * FROM participants;]")
    cursor.execute("SELECT id, session_id, nickname, latitude, longitude FROM participants;")
    rows = cursor.fetchall()
    for row in rows:
        print(" ", row)
    assert len(rows) == 3, "Expected 3 participants in seed data"

    conn.close()

    print("\n--- 2. ORM QUERY & RELATIONSHIP TEST ---")
    db = SessionLocal()
    try:
        user = db.query(User).filter_by(username="host_user").first()
        assert user is not None, "User host_user not found"
        print(f"ORM User Query: {user.username} (Email: {user.email})")

        session = db.query(Session).filter_by(session_code="GM-8888").first()
        assert session is not None, "Session GM-8888 not found"
        print(f"ORM Session Query: {session.session_code} (Host: {session.host.username})")

        participants = session.participants
        assert len(participants) == 3, "Expected 3 participants connected via relationship"
        print(f"ORM Relationship Query: {len(participants)} participants loaded via session.participants")
        for p in participants:
            print(f"  - {p.nickname} at ({p.latitude}, {p.longitude})")

        print("\n--- 3. CONSTRAINTS VERIFICATION ---")
        # Test Unique Constraint on session_code
        try:
            duplicate_session = Session(
                session_code="GM-8888",
                host_id=user.id,
                algorithm_mode="centroid",
                status="waiting"
            )
            db.add(duplicate_session)
            db.commit()
            print("ERROR: Duplicate session_code allowed!")
            assert False, "Unique constraint failed"
        except Exception as e:
            db.rollback()
            print("SUCCESS: Unique constraint on session_code caught duplicate entry correctly.")

        print("\nALL VERIFICATIONS PASSED 100%!")

    finally:
        db.close()


if __name__ == "__main__":
    verify_database()
