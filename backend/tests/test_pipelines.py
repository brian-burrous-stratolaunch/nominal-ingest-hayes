import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.main import app
from app.db import Base
from app.routers_pipelines import get_db
from uuid import uuid4
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

# Set up in-memory SQLite test database with StaticPool
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

# Dependency override
def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

# Patch redis.asyncio.from_url for all tests
class DummyRedis:
    async def __aenter__(self):
        return self
    async def __aexit__(self, exc_type, exc, tb):
        pass
    async def publish(self, *args, **kwargs):
        return 1
    async def close(self):
        pass

@pytest.fixture(autouse=True)
def patch_redis():
    async def dummy_from_url(*args, **kwargs):
        return DummyRedis()
    with patch("redis.asyncio.from_url", side_effect=dummy_from_url):
        yield

client = TestClient(app)

# Example pipeline payload
def example_pipeline_payload():
    return {
        "pipeline_name": "Test Pipeline",
        "dataset_rid": "RID123",
        "dataset_name": "Test Dataset",
        "source_directory": "/data/source",
        "recurring": True,
        "archived": False,
        "last_ingest_time": datetime.now(timezone.utc).isoformat(),
        "asset_type": "talon",
        "asset_id": str(uuid4()),
        "dataset_type": "tm_iads",
        "status_type": "queued"
    }

def test_create_and_get_pipeline():
    # Create
    payload = example_pipeline_payload()
    response = client.post("/pipelines/", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["pipeline_name"] == payload["pipeline_name"]
    pipeline_uuid = data["pipeline_uuid"]

    # Get
    get_resp = client.get(f"/pipelines/{pipeline_uuid}")
    assert get_resp.status_code == 200
    get_data = get_resp.json()
    assert get_data["pipeline_uuid"] == pipeline_uuid


def test_list_pipelines():
    response = client.get("/pipelines/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_update_pipeline():
    # Create
    payload = example_pipeline_payload()
    response = client.post("/pipelines/", json=payload)
    pipeline_uuid = response.json()["pipeline_uuid"]
    # Update
    payload["pipeline_name"] = "Updated Pipeline"
    update_resp = client.put(f"/pipelines/{pipeline_uuid}", json=payload)
    assert update_resp.status_code == 200
    assert update_resp.json()["pipeline_name"] == "Updated Pipeline"


def test_delete_pipeline():
    # Create
    payload = example_pipeline_payload()
    response = client.post("/pipelines/", json=payload)
    pipeline_uuid = response.json()["pipeline_uuid"]
    # Delete
    del_resp = client.delete(f"/pipelines/{pipeline_uuid}")
    assert del_resp.status_code == 204
    # Confirm deletion
    get_resp = client.get(f"/pipelines/{pipeline_uuid}")
    assert get_resp.status_code == 404


def test_get_asset_types():
    resp = client.get("/pipelines/asset_types")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert set(["talon", "roc", "shaker_table", "thermal_chamber"]).issubset(set(data))


def test_get_dataset_types():
    resp = client.get("/pipelines/dataset_types")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert set(["tm_iads", "avi_laptop"]).issubset(set(data))
