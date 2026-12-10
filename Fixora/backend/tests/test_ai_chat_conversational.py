from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.aishe import AISHECollege, AISHEUniversity
from app.models.models import User


def _setup_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    with SessionLocal() as db:
        u1 = AISHEUniversity(aishe_code="U-0001", name="Delhi University", state="Delhi")
        u2 = AISHEUniversity(aishe_code="U-0002", name="Anna University", state="Tamil Nadu")
        u3 = AISHEUniversity(aishe_code="U-0003", name="Madras University", state="Tamil Nadu")
        db.add_all([u1, u2, u3])
        db.flush()
        db.add_all(
            [
                AISHECollege(aishe_code="C-0001", name="College A", state="Maharashtra", parent_university_id=u1.id),
                AISHECollege(aishe_code="C-0002", name="College B", state="Maharashtra", parent_university_id=u2.id),
                AISHECollege(aishe_code="C-0003", name="College C", state="Delhi", parent_university_id=u1.id),
            ]
        )
        db.commit()
    return SessionLocal


def test_conversational_intelligence_suite():
    SessionLocal = _setup_db()
    current_user = {"user": User(id=1, email="u1@example.com", role="citizen")}

    def override_get_db():
        with SessionLocal() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: current_user["user"]

    try:
        client = TestClient(app)

        # 1-2. Multi-turn AISHE university & college follow-ups
        c1 = client.post("/api/v1/chat/conversations").json()["conversation"]["id"]
        r1 = client.post(f"/api/v1/chat/conversations/{c1}/messages", json={"message": "How many universities are available?"})
        assert r1.status_code == 200
        assert "3 universities" in r1.json()["assistant_message"]["content"]

        r2 = client.post(f"/api/v1/chat/conversations/{c1}/messages", json={"message": "How many colleges?"})
        assert r2.status_code == 200
        assert "3 colleges" in r2.json()["assistant_message"]["content"]

        r3 = client.post(f"/api/v1/chat/conversations/{c1}/messages", json={"message": "Which state has the most?"})
        assert r3.status_code == 200
        assert "Maharashtra" in r3.json()["assistant_message"]["content"]

        # 3-5. Fixora features, second feature, simplify, and memory recall
        c2 = client.post("/api/v1/chat/conversations").json()["conversation"]["id"]
        f1 = client.post(f"/api/v1/chat/conversations/{c2}/messages", json={"message": "What is Fixora?"})
        assert f1.status_code == 200

        f2 = client.post(f"/api/v1/chat/conversations/{c2}/messages", json={"message": "Explain the second feature."})
        assert f2.status_code == 200
        assert "Community & Project Collaboration" in f2.json()["assistant_message"]["content"]

        f3 = client.post(f"/api/v1/chat/conversations/{c2}/messages", json={"message": "Can you simplify that?"})
        assert f3.status_code == 200
        assert "In short:" in f3.json()["assistant_message"]["content"]

        f4 = client.post(f"/api/v1/chat/conversations/{c2}/messages", json={"message": "What did I just ask you?"})
        assert f4.status_code == 200
        assert "previously asked" in f4.json()["assistant_message"]["content"]

        # 6. Civic feedback explanation follow-up
        fb1 = client.post(f"/api/v1/chat/conversations/{c2}/messages", json={"message": "Can you explain the civic feedback analysis process?"})
        assert fb1.status_code == 200
        assert "Triage & Classification" in fb1.json()["assistant_message"]["content"]

        # 7. History ordering
        conv_detail = client.get(f"/api/v1/chat/conversations/{c2}").json()["conversation"]
        msgs = conv_detail["messages"]
        assert len(msgs) == 10
        assert msgs[0]["role"] == "user"
        assert msgs[1]["role"] == "assistant"

        # 8. Empty conversation history
        c_empty = client.post("/api/v1/chat/conversations").json()["conversation"]["id"]
        e1 = client.post(f"/api/v1/chat/conversations/{c_empty}/messages", json={"message": "What did I just ask?"})
        assert e1.status_code == 200
        assert "start of our conversation" in e1.json()["assistant_message"]["content"]

        # 9. Long conversation handling (10+ turns)
        for i in range(6):
            lr = client.post(f"/api/v1/chat/conversations/{c_empty}/messages", json={"message": f"Tell me more about Fixora turn {i}"})
            assert lr.status_code == 200

        # 10. User conversation isolation
        current_user["user"] = User(id=2, email="u2@example.com", role="citizen")
        iso = client.get(f"/api/v1/chat/conversations/{c1}")
        assert iso.status_code == 403
        iso_post = client.post(f"/api/v1/chat/conversations/{c1}/messages", json={"message": "hi"})
        assert iso_post.status_code == 403
    finally:
        app.dependency_overrides.clear()
