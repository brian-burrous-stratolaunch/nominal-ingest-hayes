from sqlalchemy.orm import Session
from uuid import UUID
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List
from app import models_pipelines
from app.db import get_db
from app import schemas_pipelines
from fastapi.responses import JSONResponse
import os
import redis.asyncio as redis

router = APIRouter(prefix="/api/pipelines", tags=["pipelines"])

@router.get("/asset_types", response_model=List[str], dependencies=[])
def get_asset_types(db: Session = Depends(get_db)):
    """Return all distinct asset types from pipelines."""
    asset_types = db.query(models_pipelines.Pipeline.asset_type).distinct().all()
    return [at[0] for at in asset_types if at[0] is not None]

@router.get("/dataset_types", response_model=List[str], dependencies=[])
def get_dataset_types(db: Session = Depends(get_db)):
    """Return all distinct dataset types from pipelines."""
    dataset_types = db.query(models_pipelines.Pipeline.dataset_type).distinct().all()
    return [dt[0] for dt in dataset_types if dt[0] is not None]

@router.get("/test_types", response_model=List[str], dependencies=[])
def get_test_types(db: Session = Depends(get_db)):
    """Return all distinct test types from pipelines."""
    test_types = db.query(models_pipelines.Pipeline.test_type).distinct().all()
    return [tt[0] for tt in test_types if tt[0] is not None]

@router.get("/", response_model=List[schemas_pipelines.PipelineOut])
def list_pipelines(db: Session = Depends(get_db)):
    # Custom status order: running, queued, ready, done, error, then others
    status_order = [
        "running",
        "queued",
        "ready",
        "done",
        "error"
    ]
    pipelines = db.query(models_pipelines.Pipeline).all()
    def status_sort_key(p: models_pipelines.Pipeline):
        try:
            return status_order.index(p.status_type.value)
        except ValueError:
            return len(status_order)
    pipelines_sorted = sorted(pipelines, key=status_sort_key)
    return pipelines_sorted

@router.post("/", response_model=schemas_pipelines.PipelineOut, status_code=status.HTTP_201_CREATED)
async def create_pipeline(pipeline: schemas_pipelines.PipelineCreate, db: Session = Depends(get_db)):
    db_pipeline = models_pipelines.Pipeline(**pipeline.model_dump())
    db.add(db_pipeline)
    db.commit()
    db.refresh(db_pipeline)
    # Notify websockets
    r = await redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True)
    await r.publish("ws_broadcast", "refresh")
    await r.close()
    return db_pipeline

@router.get("/{pipeline_uuid}", response_model=schemas_pipelines.PipelineOut)
def get_pipeline(pipeline_uuid: UUID, db: Session = Depends(get_db)):
    pipeline = db.query(models_pipelines.Pipeline).filter(models_pipelines.Pipeline.pipeline_uuid == pipeline_uuid).first()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    return pipeline

@router.put("/{pipeline_uuid}", response_model=schemas_pipelines.PipelineOut)
async def update_pipeline(pipeline_uuid: UUID, pipeline: schemas_pipelines.PipelineUpdate, db: Session = Depends(get_db)):
    db_pipeline = db.query(models_pipelines.Pipeline).filter(models_pipelines.Pipeline.pipeline_uuid == pipeline_uuid).first()
    if not db_pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    if db_pipeline.status_type in ["queued", "running"]:
        raise HTTPException(status_code=400, detail="Cannot modify a queued or running pipeline.")
    for key, value in pipeline.model_dump().items():
        setattr(db_pipeline, key, value)
    db.commit()
    db.refresh(db_pipeline)
    # Notify websockets
    r = await redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True)
    await r.publish("ws_broadcast", "refresh")
    await r.close()
    return db_pipeline

# Status-only update route
from pydantic import BaseModel
class PipelineStatusUpdate(BaseModel):
    status_type: str

@router.put("/{pipeline_uuid}/status", response_model=schemas_pipelines.PipelineOut)
async def update_pipeline_status_only(pipeline_uuid: UUID, status_update: PipelineStatusUpdate, db: Session = Depends(get_db)):
    db_pipeline = db.query(models_pipelines.Pipeline).filter(models_pipelines.Pipeline.pipeline_uuid == pipeline_uuid).first()
    if not db_pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    db_pipeline.status_type = status_update.status_type
    db.commit()
    db.refresh(db_pipeline)
    # Notify websockets
    r = await redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True)
    await r.publish("ws_broadcast", "refresh")
    await r.close()
    return db_pipeline

@router.delete("/{pipeline_uuid}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pipeline(pipeline_uuid: UUID, db: Session = Depends(get_db)):
    db_pipeline = db.query(models_pipelines.Pipeline).filter(models_pipelines.Pipeline.pipeline_uuid == pipeline_uuid).first()
    if not db_pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    if db_pipeline.status_type in ["queued", "running"]:
        raise HTTPException(status_code=400, detail="Cannot delete a queued or running pipeline.")
    db.delete(db_pipeline)
    db.commit()
    # Notify websockets
    r = await redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True)
    await r.publish("ws_broadcast", "refresh")
    await r.close()