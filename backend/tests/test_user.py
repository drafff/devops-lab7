import os
import sys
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
from user_backend.models.user import User
import user_backend.db.session as db_session_module


@pytest.fixture
def client(monkeypatch):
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
            self._session = self._maker()
            return self._session

        def __exit__(self, exc_type, exc_val, exc_tb):
            if exc_type is not None:
                self._session.rollback()
            else:
                self._session.commit()
            self._session.close()
            self._session = None
            return False

    user_endpoint_module = sys.modules["user_backend.routers.user"]
    monkeypatch.setattr(user_endpoint_module, "Database", TestDatabase)
    monkeypatch.setattr(db_session_module, "Database", TestDatabase)

    with TestDatabase() as db:
        db.add_all([
            User(name="Ivan Ivanov", age=25, male=True),
            User(name="Petr Petrov", age=30, male=True),
        ])
        db.commit()

    with TestClient(app) as test_client:
        yield test_client

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_get_users(client):
    response = client.get("/api/v1/users/")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["name"] == "Ivan Ivanov"


def test_get_existed_user(client):
    response = client.get("/api/v1/users/1")
    assert response.status_code == 200
    assert response.json() == {
        "id": 1,
        "name": "Ivan Ivanov",
        "age": 25,
        "male": True,
    }


def test_get_unexisted_user(client):
    response = client.get("/api/v1/users/999")
    assert response.status_code == 404


def test_create_user(client):
    payload = {"name": "Sergey Sergeev", "age": 28, "male": True}
    response = client.post("/api/v1/users/", json=payload)
    assert response.status_code == 201
    created_id = response.json()
    assert isinstance(created_id, int)

    get_resp = client.get(f"/api/v1/users/{created_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["name"] == "Sergey Sergeev"


def test_update_user(client):
    payload = {"name": "Updated Petr", "age": 31}
    response = client.put("/api/v1/users/2", json=payload)
    assert response.status_code == 204

    get_resp = client.get("/api/v1/users/2")
    assert get_resp.status_code == 200
    assert get_resp.json()["name"] == "Updated Petr"
    assert get_resp.json()["age"] == 31


def test_delete_user(client):
    response = client.delete("/api/v1/users", params={"user_id": 2})
    assert response.status_code == 204

    get_resp = client.get("/api/v1/users/2")
    assert get_resp.status_code == 404
