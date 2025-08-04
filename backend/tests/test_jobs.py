import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch
from app.main import app
from app.db import get_db
from app.db import Base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Set up in-memory SQLite test database with StaticPool
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(autouse=True)
def patch_redis():
    async def dummy_from_url(*args, **kwargs):
        mock_redis = AsyncMock()
        mock_redis.__aenter__.return_value = mock_redis
        return mock_redis
    with patch("redis.asyncio.from_url", side_effect=dummy_from_url):
        yield

client = TestClient(app)

def test_redis_job_creation():
    payload = {"pipeline_uuid": "test-uuid-1234"}
    with patch("rq.Queue.enqueue") as mock_enqueue:
        mock_enqueue.return_value.get_id.return_value = "mock-job-id"
        response = client.post("/jobs/", json=payload)
        assert response.status_code in (200, 201)
        # Optionally, check that enqueue was called
        mock_enqueue.assert_called_once()
        # Further assertions can be added based on your API's response

# TO-DO: Add Cancel Test