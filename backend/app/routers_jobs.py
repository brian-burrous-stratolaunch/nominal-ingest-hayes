from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel
import os
import rq
import redis.asyncio as aioredis
from sqlalchemy.orm import Session
from app.db import get_db
from app.models_pipelines import Pipeline, StatusTypeEnum

router = APIRouter(prefix="/api/jobs", tags=["jobs"])

# Set up Redis connection and RQ queue (sync for RQ, async for ws notification)
redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
from redis import Redis
redis_conn = Redis.from_url(redis_url)
queue = rq.Queue("pipelines", connection=redis_conn)

class JobRequest(BaseModel):
    pipeline_uuid: str

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_job(job: JobRequest, db: Session = Depends(get_db)):
    # Enqueue the job to the ingest worker
    rq_job = queue.enqueue("ingest_worker.process_pipeline", job.pipeline_uuid)
    pipeline = db.query(Pipeline).filter(Pipeline.pipeline_uuid == job.pipeline_uuid).first()
    if pipeline:
        pipeline.status_type = StatusTypeEnum.queued
        db.commit()
    r = await aioredis.from_url(redis_url, decode_responses=True)
    await r.publish("ws_broadcast", "refresh")
    await r.close()
    return {"job_id": rq_job.get_id(), "status": "queued"}

class CancelJobRequest(BaseModel):
    pipeline_uuid: str

@router.post("/cancel", status_code=status.HTTP_200_OK)
async def cancel_job(cancel: CancelJobRequest, db: Session = Depends(get_db)):
    # Find job in queue and remove it
    jobs = queue.jobs
    job_to_cancel = None
    for job in jobs:
        if job.args and str(cancel.pipeline_uuid) in [str(a) for a in job.args]:
            job_to_cancel = job
            break
    if job_to_cancel:
        job_to_cancel.cancel()
        queue.remove(job_to_cancel)
    # Restore pipeline status to ready
    pipeline = db.query(Pipeline).filter(Pipeline.pipeline_uuid == cancel.pipeline_uuid).first()
    if pipeline:
        pipeline.status_type = StatusTypeEnum.ready
        db.commit()
    r = await aioredis.from_url(redis_url, decode_responses=True)
    await r.publish("ws_broadcast", "refresh")
    await r.close()
    return {"status": "cancelled"}
