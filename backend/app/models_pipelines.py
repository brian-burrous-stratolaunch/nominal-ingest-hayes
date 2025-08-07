from sqlalchemy import Column, String, Boolean, DateTime, Enum, Integer
from sqlalchemy.dialects.postgresql import UUID
import uuid
from app.db import Base
import enum

class StatusTypeEnum(str, enum.Enum):
    running = "running"
    queued = "queued"
    ready = "ready"
    done = "done"
    error = "error"
    archived = "archived"
    # Add more as needed

class Pipeline(Base):
    __tablename__ = "pipelines"
    pipeline_uuid = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ingest_uuid = Column(UUID(as_uuid=True), nullable=False)
    pipeline_name = Column(String, nullable=False)
    dataset_rid = Column(String, nullable=False)
    source_directory = Column(String, nullable=False)
    recurring = Column(Boolean, default=False)
    archived = Column(Boolean, default=False)
    last_ingest_time = Column(DateTime, nullable=True)
    last_scan_time = Column(DateTime, nullable=True)
    status_type = Column(Enum(StatusTypeEnum), nullable=False)
    asset_type = Column(String, nullable=False)
    asset_id = Column(Integer, nullable=False)
    dataset_type = Column(String, nullable=False)
    test_type = Column(String, nullable=False)