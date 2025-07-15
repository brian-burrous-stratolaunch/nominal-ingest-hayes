from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List
from app import models, schemas
from app.db import SessionLocal

router = APIRouter(prefix="/pipelines", tags=["pipelines"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/", response_model=List[schemas.PipelineOut])
def list_pipelines(db: Session = Depends(get_db)):
    return db.query(models.Pipeline).all()

@router.post("/", response_model=schemas.PipelineOut, status_code=status.HTTP_201_CREATED)
def create_pipeline(pipeline: schemas.PipelineCreate, db: Session = Depends(get_db)):
    db_pipeline = models.Pipeline(**pipeline.model_dump())
    db.add(db_pipeline)
    db.commit()
    db.refresh(db_pipeline)
    return db_pipeline

@router.get("/{pipeline_uuid}", response_model=schemas.PipelineOut)
def get_pipeline(pipeline_uuid: UUID, db: Session = Depends(get_db)):
    pipeline = db.query(models.Pipeline).filter(models.Pipeline.pipeline_uuid == pipeline_uuid).first()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    return pipeline

@router.put("/{pipeline_uuid}", response_model=schemas.PipelineOut)
def update_pipeline(pipeline_uuid: UUID, pipeline: schemas.PipelineUpdate, db: Session = Depends(get_db)):
    db_pipeline = db.query(models.Pipeline).filter(models.Pipeline.pipeline_uuid == pipeline_uuid).first()
    if not db_pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    for key, value in pipeline.model_dump().items():
        setattr(db_pipeline, key, value)
    db.commit()
    db.refresh(db_pipeline)
    return db_pipeline

@router.delete("/{pipeline_uuid}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pipeline(pipeline_uuid: UUID, db: Session = Depends(get_db)):
    db_pipeline = db.query(models.Pipeline).filter(models.Pipeline.pipeline_uuid == pipeline_uuid).first()
    if not db_pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    db.delete(db_pipeline)
    db.commit()
