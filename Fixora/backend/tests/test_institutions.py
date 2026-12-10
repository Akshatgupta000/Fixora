from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.database.session import get_db
from app.database.base import Base
from app.main import app
from app.models.models import User
from app.scripts.import_institutions import import_institutions


def _setup_test_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return TestingSessionLocal


def test_import_institutions_idempotent_and_api():
    TestingSessionLocal = _setup_test_db()
    data_dir = Path(__file__).resolve().parents[2] / "data" / "aishe" / "universities"

    with TestingSessionLocal() as db:
        first_summary = import_institutions(db, data_dir, academic_year="2023-24")
        assert first_summary["valid_unique_records"] == 1362
        assert first_summary["inserted"] == 1362
        assert first_summary["duplicate_rows_in_source"] == 0

        second_summary = import_institutions(db, data_dir, academic_year="2023-24")
        assert second_summary["inserted"] == 0
        assert second_summary["updated"] == 0
        assert second_summary["unchanged"] == 1362

    def override_get_db():
        with TestingSessionLocal() as db:
            yield db

    def override_get_current_user():
        return User(id=1, email="citizen@example.com", role="citizen")

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user
    try:
        client = TestClient(app)

        res = client.get("/api/v1/institutions?limit=5")
        assert res.status_code == 200
        payload = res.json()
        assert payload["total"] == 1362
        assert len(payload["items"]) == 5

        search_res = client.get("/api/v1/institutions/search?q=Delhi&limit=5")
        assert search_res.status_code == 200
        assert len(search_res.json()) > 0

        first_id = payload["items"][0]["id"]
        detail_res = client.get(f"/api/v1/institutions/{first_id}")
        assert detail_res.status_code == 200
        assert detail_res.json()["id"] == first_id
    finally:
        app.dependency_overrides.clear()
