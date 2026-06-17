"""Shared pytest fixtures for FlagFlow backend tests."""
import asyncio
import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_db():
    """Mock async database session."""
    db = AsyncMock()
    db.commit = AsyncMock()
    db.flush  = AsyncMock()
    db.refresh = AsyncMock()
    db.add    = MagicMock()
    db.delete = AsyncMock()
    db.execute = AsyncMock()
    db.get    = AsyncMock(return_value=None)
    return db


@pytest.fixture
def mock_redis():
    """Mock Redis client."""
    r = AsyncMock()
    r.get    = AsyncMock(return_value=None)
    r.setex  = AsyncMock()
    r.delete = AsyncMock()
    r.incr   = AsyncMock(return_value=1)
    r.publish = AsyncMock()
    return r
