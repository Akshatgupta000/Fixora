import json
import time

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.database.session import get_db
from app.main import app
from app.models.aishe import AISHEUniversity
from app.models.models import Base, Conversation, Message, User
from app.services.ai_data_tools import AIDataTools
from app.services.chat_service import ChatService
from app.services.doc_rag_service import DocRAGService


def _setup_test_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


def test_deterministic_routing_avoids_unnecessary_work():
    assert ChatService._classify_route("hello", []) == "general"
    assert ChatService._classify_route("thanks for the help", []) == "general"
    assert ChatService._classify_route("How many feedback reports are critical?", []) == "data"
    assert ChatService._classify_route("What is the Fixora architecture?", []) == "docs"
    assert ChatService._classify_route("How does Fixora prioritize critical feedback reports?", []) == "complex"


def test_rag_query_cache_warmup_and_speed():
    rag = DocRAGService.get_instance()
    t0 = time.perf_counter()
    first = rag.retrieve("Fixora architecture", top_k=3, min_score=0.06)
    cold_ms = (time.perf_counter() - t0) * 1000.0

    t1 = time.perf_counter()
    second = rag.retrieve("Fixora architecture", top_k=3, min_score=0.06)
    warm_ms = (time.perf_counter() - t1) * 1000.0

    assert first == second
    assert warm_ms < 5.0 or warm_ms <= cold_ms


def test_aishe_list_universities_by_state():
    SessionLocal = _setup_test_db()
    with SessionLocal() as db:
        db.add(AISHEUniversity(aishe_code="U-001", name="Delhi University", state="Delhi", university_type="Central"))
        db.commit()
        rows = AIDataTools.list_universities_by_state(db, "Delhi", limit=5)
        assert len(rows) == 1
        assert rows[0]["name"] == "Delhi University"


def test_sse_streaming_endpoint_persists_and_enforces_auth_isolation():
    SessionLocal = _setup_test_db()
    with SessionLocal() as db:
        u1 = User(id=1, name="User One", email="u1@example.com", password="x", role="citizen", is_active=True)
        u2 = User(id=2, name="User Two", email="u2@example.com", password="x", role="citizen", is_active=True)
        db.add_all([u1, u2])
        db.commit()
        conv = Conversation(id=10, user_id=1, title="Test Stream", is_active=True)
        db.add(conv)
        db.commit()

    def override_get_db():
        with SessionLocal() as db:
            yield db

    active_user = {"user": User(id=1, name="User One", email="u1@example.com", role="citizen", is_active=True)}
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: active_user["user"]

    try:
        client = TestClient(app)
        resp = client.post("/api/v1/chat/conversations/10/messages/stream", json={"message": "What is Fixora?"})
        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers.get("content-type", "")

        events = []
        for block in resp.text.strip().split("\n\n"):
            for line in block.splitlines():
                if line.startswith("data: "):
                    events.append(json.loads(line[6:]))

        types = [e["type"] for e in events]
        assert "meta" in types
        assert "chunk" in types
        assert "done" in types

        with SessionLocal() as db:
            msgs = db.query(Message).filter(Message.conversation_id == 10).all()
            assert len(msgs) == 2

        # Cross-user isolation check
        active_user["user"] = User(id=2, name="User Two", email="u2@example.com", role="citizen", is_active=True)
        forbidden = client.post("/api/v1/chat/conversations/10/messages/stream", json={"message": "hello"})
        assert forbidden.status_code == 403
    finally:
        app.dependency_overrides.clear()

    # Missing auth check
    client_no_auth = TestClient(app)
    unauth = client_no_auth.post("/api/v1/chat/conversations/10/messages/stream", json={"message": "hello"})
    assert unauth.status_code == 401
