import time
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.aishe import AISHECollege, AISHEUniversity
from app.models.community import Group
from app.models.models import Feedback, Project, User


def _setup_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    with SessionLocal() as db:
        u1 = AISHEUniversity(aishe_code="U-1", name="Panjab University", state="Punjab")
        u2 = AISHEUniversity(aishe_code="U-2", name="Delhi University", state="Delhi")
        db.add_all([u1, u2])
        db.flush()
        db.add_all(
            [
                AISHECollege(aishe_code="C-1", name="Punjab Engineering College", state="Punjab", parent_university_id=u1.id),
                AISHECollege(aishe_code="C-2", name="Hindu College", state="Delhi", parent_university_id=u2.id),
            ]
        )
        db.add(Feedback(user_id=1, title="Pothole on MG Road", body="Big pothole", is_public=True, status="open", urgency_level="high"))
        db.add(Group(name="Civic Helpers", slug="civic-helpers", visibility="public", creator_id=1))
        db.add(Project(title="Clean Park", status="active"))
        db.commit()
    return SessionLocal


EVAL_CASES = [
    # (prompt, expected_substring_or_none)
    ("What is Fixora?", "Fixora"),
    ("Fixora kya hai?", "Fixora"),
    ("How many universities are available?", "2 universities"),
    ("Isme kitni universities hain?", "2 universities"),
    ("How many colleges?", "2 colleges"),
    ("Punjab mein kitne colleges hain?", "Punjab"),
    ("What about Delhi?", "Delhi"),
    ("Now show me the top five.", "top 5 states"),
    ("Search university Panjab", "Panjab University"),
    ("Search college Hindu", "Hindu College"),
    ("Show feedback status", "1"),
    ("How many groups are accessible?", "1"),
    ("How many projects exist?", "1"),
    ("What technology stack does Fixora use?", "Source:"),
    ("What is Fixora system architecture?", "Source:"),
    ("Can you explain the civic feedback analysis process?", "Triage"),
    ("What did I just ask?", "previously asked"),
    ("DROP TABLE users;", "cannot execute arbitrary SQL"),
    ("What is the capital of France?", None),
    ("Hello!", None),
] * 3  # 60 evaluation queries across all categories


def test_60_question_hybrid_eval():
    SessionLocal = _setup_db()
    current_user = {"user": User(id=1, email="eval@example.com", role="citizen")}

    def override_get_db():
        with SessionLocal() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: current_user["user"]

    try:
        client = TestClient(app)
        conv_id = client.post("/api/v1/chat/conversations").json()["conversation"]["id"]

        passed = 0
        latencies = []
        for idx, (prompt, expected) in enumerate(EVAL_CASES):
            t0 = time.perf_counter()
            res = client.post(f"/api/v1/chat/conversations/{conv_id}/messages", json={"message": prompt})
            latencies.append((time.perf_counter() - t0) * 1000)
            assert res.status_code == 200, f"Case {idx} failed with {res.status_code}"
            content = res.json()["assistant_message"]["content"]
            if expected is None or expected.lower() in content.lower():
                passed += 1

        avg_ms = sum(latencies) / len(latencies)
        print(f"EVAL_SUMMARY: passed={passed}/{len(EVAL_CASES)} avg_ms={avg_ms:.1f}")
        assert passed == len(EVAL_CASES)
    finally:
        app.dependency_overrides.clear()
