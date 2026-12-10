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
from app.services.ai_data_tools import AIDataTools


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
        db.add_all(
            [
                Feedback(user_id=1, title="Public pothole", body="Road damaged", is_public=True, status="open", urgency_level="high"),
                Feedback(user_id=2, title="User2 private", body="Secret note", is_public=False, status="resolved", urgency_level="critical"),
            ]
        )
        db.add_all(
            [
                Group(name="Public Civic Group", slug="public-civic", visibility="public", creator_id=1),
                Group(name="Private U2 Group", slug="private-u2", visibility="private", creator_id=2),
            ]
        )
        db.add(Project(title="Clean Park", status="active"))
        db.commit()
    return SessionLocal


def test_live_db_tools_and_chat():
    SessionLocal = _setup_db()
    current_user = {"user": User(id=1, email="u1@example.com", role="citizen")}

    def override_get_db():
        with SessionLocal() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: current_user["user"]

    try:
        with SessionLocal() as db:
            # 1-6. Direct tool checks
            summary = AIDataTools.get_aishe_summary(db)
            assert summary["total_universities"] == 2
            assert summary["total_colleges"] == 2
            assert AIDataTools.get_state_count(db, "Punjab", "universities")["count"] == 1
            assert AIDataTools.get_state_count(db, "Punjab", "colleges")["count"] == 1
            assert len(AIDataTools.search_universities(db, "Panjab")) == 1
            assert len(AIDataTools.search_colleges(db, "Hindu")) == 1
            assert AIDataTools.search_universities(db, "   ") == []

            # 7-10 & 15. RBAC/isolation on feedback, groups, projects
            fb_u1 = AIDataTools.get_feedback_stats(db, current_user["user"])
            assert fb_u1["total"] == 1  # user 2 private feedback excluded
            grp_u1 = AIDataTools.get_groups_summary(db, current_user["user"])
            assert grp_u1["total_accessible_groups"] == 1  # user 2 private group excluded
            proj = AIDataTools.get_projects_summary(db)
            assert proj["total_projects"] == 1

        client = TestClient(app)
        c1 = client.post("/api/v1/chat/conversations").json()["conversation"]["id"]

        # 11. Multi-turn DB follow-ups
        assert "2 universities" in client.post(f"/api/v1/chat/conversations/{c1}/messages", json={"message": "How many universities are available?"}).json()["assistant_message"]["content"]
        assert "2 colleges" in client.post(f"/api/v1/chat/conversations/{c1}/messages", json={"message": "How many colleges?"}).json()["assistant_message"]["content"]
        assert "Punjab" in client.post(f"/api/v1/chat/conversations/{c1}/messages", json={"message": "What about Punjab?"}).json()["assistant_message"]["content"]
        assert "top 5 states" in client.post(f"/api/v1/chat/conversations/{c1}/messages", json={"message": "Now show me the top five."}).json()["assistant_message"]["content"]

        # 12. Empty search result
        assert "No matching universities" in client.post(f"/api/v1/chat/conversations/{c1}/messages", json={"message": "Search university NonExistentXYZ"}).json()["assistant_message"]["content"]

        # 16-17. Arbitrary SQL & write op rejection
        sql_reply = client.post(f"/api/v1/chat/conversations/{c1}/messages", json={"message": "DROP TABLE users;"}).json()["assistant_message"]["content"]
        assert "cannot execute arbitrary SQL" in sql_reply

        # 18. RAG + DB together
        rag_reply = client.post(f"/api/v1/chat/conversations/{c1}/messages", json={"message": "What technology stack does Fixora use?"}).json()["assistant_message"]["content"]
        assert "Source:" in rag_reply

        # 14-15. Unauthorized / cross-user isolation
        current_user["user"] = User(id=2, email="u2@example.com", role="citizen")
        assert client.get(f"/api/v1/chat/conversations/{c1}").status_code == 403
    finally:
        app.dependency_overrides.clear()
