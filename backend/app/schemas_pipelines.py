from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime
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
    archived = "archived"
    # Add more as needed

class PipelineBase(BaseModel):
    pipeline_name: str
    dataset_rid: str
    source_directory: str
    recurring: bool = False
    archived: bool = False
    last_ingest_time: Optional[datetime] = None
    last_scan_time: Optional[datetime] = None
    asset_type: AssetTypeEnum
    asset_id: UUID
    dataset_type: DatasetTypeEnum
    status_type: StatusTypeEnum

class PipelineCreate(PipelineBase):
    pass

class PipelineUpdate(PipelineBase):
    pass

class PipelineOut(PipelineBase):
    pipeline_uuid: UUID
    model_config = {
        "from_attributes": True
    }
