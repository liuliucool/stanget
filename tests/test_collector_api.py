"""Tests for Collector API endpoints."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from web.backend.database import get_db, Base
from web.backend.models import User  # noqa: F401 — ensure model is registered on Base
from web.backend.auth import hash_password, create_access_token
from web.backend.routers import collectors as collectors_router

from tradingagents.dataflows.db_models import DataCollectionBase

# Trigger collector registration
import tradingagents.collectors.implementations  # noqa: F401


# ---------------------------------------------------------------------------
# Test app (no startup events)
# ---------------------------------------------------------------------------


def _make_test_app(db_session_factory):
    """Create a minimal FastAPI app with only the collectors router."""
    test_app = FastAPI()
    test_app.include_router(
        collectors_router.router, prefix="/api/collectors"
    )

    def _override_get_db():
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    test_app.dependency_overrides[get_db] = _override_get_db
    return test_app


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def db_engine():
    """In-memory SQLite engine with all tables."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    DataCollectionBase.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session_factory(db_engine):
    """Session factory bound to the test engine."""
    return sessionmaker(bind=db_engine)


@pytest.fixture()
def db_session(db_session_factory):
    """DB session for direct assertions."""
    session = db_session_factory()
    yield session
    session.close()


@pytest.fixture()
def admin_token(db_session_factory):
    """Create an admin user and return a JWT token."""
    db = db_session_factory()
    user = User(
        username="admin",
        email="admin@test.com",
        password_hash=hash_password("admin123"),
        role="admin",
        is_active=True,
    )
    db.add(user)
    db.commit()
    token = create_access_token({"sub": "admin"})
    db.close()
    return token


@pytest.fixture()
def user_token(db_session_factory):
    """Create a regular user and return a JWT token."""
    db = db_session_factory()
    user = User(
        username="regular",
        email="regular@test.com",
        password_hash=hash_password("user123"),
        role="user",
        is_active=True,
    )
    db.add(user)
    db.commit()
    token = create_access_token({"sub": "regular"})
    db.close()
    return token


@pytest.fixture()
def client(db_session_factory):
    """Test client with overridden DB dependency."""
    test_app = _make_test_app(db_session_factory)
    with TestClient(test_app) as c:
        yield c


def _seed_collectors(db_session_factory):
    """Seed collector_registry table with test data."""
    db = db_session_factory()
    from web.backend.services.collector_service import CollectorService

    service = CollectorService()
    service.sync_registry(db)
    db.close()


# ---------------------------------------------------------------------------
# Tests: list_collectors auth
# ---------------------------------------------------------------------------


class TestListCollectorsAuth:
    def test_401_without_token(self, client: TestClient):
        """GET /api/collectors returns 401 without auth token."""
        resp = client.get("/api/collectors")
        assert resp.status_code == 401

    def test_403_for_regular_user(self, client: TestClient, user_token: str):
        """GET /api/collectors returns 403 for non-admin user."""
        resp = client.get(
            "/api/collectors",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert resp.status_code == 403

    def test_200_for_admin(
        self, client: TestClient, admin_token: str, db_session_factory
    ):
        """GET /api/collectors returns 200 for admin."""
        _seed_collectors(db_session_factory)
        resp = client.get(
            "/api/collectors",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) > 0


# ---------------------------------------------------------------------------
# Tests: get_logs
# ---------------------------------------------------------------------------


class TestGetLogs:
    def test_200_for_admin(
        self, client: TestClient, admin_token: str, db_session_factory
    ):
        """GET /api/collectors/logs returns 200 for admin."""
        _seed_collectors(db_session_factory)
        resp = client.get(
            "/api/collectors/logs",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)


# ---------------------------------------------------------------------------
# Tests: get_stats
# ---------------------------------------------------------------------------


class TestGetStats:
    def test_200_for_admin(
        self, client: TestClient, admin_token: str, db_session_factory
    ):
        """GET /api/collectors/stats returns 200 for admin."""
        _seed_collectors(db_session_factory)
        resp = client.get(
            "/api/collectors/stats",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "tables" in data
        assert "total_records" in data
