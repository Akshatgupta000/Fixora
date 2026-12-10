import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["AI_PROVIDER"] = "mock"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from app.core.security import create_access_token, hash_password  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.session import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.models import User  # noqa: E402


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    import app.tasks.background as bg_tasks

    orig_session_local = bg_tasks.SessionLocal
    bg_tasks.SessionLocal = TestingSessionLocal
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        bg_tasks.SessionLocal = orig_session_local
        session.close()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def citizen_user(db_session):
    user = User(
        name="Citizen Test",
        email="citizen@example.com",
        password=hash_password("password123"),
        role="citizen",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def admin_user(db_session):
    user = User(
        name="Admin Test",
        email="admin@example.com",
        password=hash_password("password123"),
        role="admin",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def citizen_headers(citizen_user):
    token = create_access_token(citizen_user.id, {"role": citizen_user.role})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(admin_user):
    token = create_access_token(admin_user.id, {"role": admin_user.role})
    return {"Authorization": f"Bearer {token}"}

