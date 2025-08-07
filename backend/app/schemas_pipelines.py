from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime
import enum

class StatusTypeEnum(str, enum.Enum):
    running = "running"
    queued = "queued"
    ready = "ready"
    done = "done"
    error = "error"
    archived = "archived"
    # Add more as needed

class PipelineBase(BaseModel):
    ingest_uuid: UUID = Field(default_factory=UUID)
    pipeline_name: str
    dataset_rid: str
    source_directory: str
    recurring: bool = False
    archived: bool = False
    last_ingest_time: Optional[datetime] = None
    last_scan_time: Optional[datetime] = None
    asset_type: str
    asset_id: int
    dataset_type: str
    status_type: StatusTypeEnum
    test_type: str

class PipelineCreate(PipelineBase):
    pass

class PipelineUpdate(PipelineBase):
    pass

class PipelineOut(PipelineBase):
    pipeline_uuid: UUID
    model_config = {
        "from_attributes": True
    }
