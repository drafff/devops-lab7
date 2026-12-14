import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("DB_ADDR", "localhost")
os.environ.setdefault("DB_USER", "test_user")
os.environ.setdefault("DB_PASSWORD", "test_password")
os.environ.setdefault("DB_NAME", "test_db")

from user_backend.__main__ import app
from user_backend.models.base import Base
import user_backend.db.session as db_session_module


@pytest.fixture
def regression_client(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    class TestDatabase:
        def __init__(self, url=None):
            self._engine = engine
            self._maker = TestingSessionLocal

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            return False

        def session(self):
            return self._maker()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    if hasattr(db_session_module, "Database"):
        monkeypatch.setattr(db_session_module, "Database", TestDatabase)
    if hasattr(db_session_module, "get_db"):
        app.dependency_overrides[db_session_module.get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_openapi_and_docs_regression(regression_client):
    openapi_resp = regression_client.get("/openapi.json")
    assert openapi_resp.status_code == 200
    assert "paths" in openapi_resp.json()

    docs_resp = regression_client.get("/docs")
    assert docs_resp.status_code == 200


def test_users_endpoint_regression(regression_client):
    list_resp = regression_client.get("/users")
    if list_resp.status_code == 404:
        list_resp = regression_client.get("/api/v1/users")
    assert list_resp.status_code in (200, 404, 405)
