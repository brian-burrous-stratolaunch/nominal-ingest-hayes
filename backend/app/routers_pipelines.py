
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List
from app import models_pipelines
from app.db import get_db
from app import schemas_pipelines
import os
import redis.asyncio as redis

router = APIRouter(prefix="/pipelines", tags=["pipelines"])

@router.get("/", response_model=List[schemas_pipelines.PipelineOut])
def list_pipelines(db: Session = Depends(get_db)):
    return db.query(models_pipelines.Pipeline).all()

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
    for key, value in pipeline.model_dump().items():
        setattr(db_pipeline, key, value)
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
    db.delete(db_pipeline)
    db.commit()
    # Notify websockets
    r = await redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True)
    await r.publish("ws_broadcast", "refresh")
    await r.close()
