from sqlalchemy import Column, String, Boolean, DateTime, Enum
from sqlalchemy.dialects.postgresql import UUID
import uuid
from app.db import Base
import enum

class AssetTypeEnum(str, enum.Enum):
    talon = "talon"
    roc = "roc"
    shaker_table = "shaker_table"
    thermal_chamber = "thermal_chamber"
    # Add more as needed

class DatasetTypeEnum(str, enum.Enum):
    tm_iads = "tm_iads"
    avi_laptop = "avi_laptop"
    # Add more as needed

class StatusTypeEnum(str, enum.Enum):
    running = "running"
    queued = "queued"
    ready = "ready"
    done = "done"
    error = "error"
    # Add more as needed

class Pipeline(Base):
    __tablename__ = "pipelines"
    pipeline_uuid = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pipeline_name = Column(String, nullable=False)
    dataset_rid = Column(String, nullable=False)
    dataset_name = Column(String, nullable=False)
    source_directory = Column(String, nullable=False)
    recurring = Column(Boolean, default=False)
    archived = Column(Boolean, default=False)
    last_ingest_time = Column(DateTime, nullable=True)
    last_scan_time = Column(DateTime, nullable=True)
    status_type = Column(Enum(StatusTypeEnum), nullable=False)
    asset_type = Column(Enum(AssetTypeEnum), nullable=False)
    asset_id = Column(UUID(as_uuid=True), nullable=False)
    dataset_type = Column(Enum(DatasetTypeEnum), nullable=False)