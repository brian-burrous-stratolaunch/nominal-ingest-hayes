

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
import os
import rq
import redis.asyncio as aioredis

router = APIRouter(prefix="/jobs", tags=["jobs"])

# Set up Redis connection and RQ queue (sync for RQ, async for ws notification)
redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
from redis import Redis
redis_conn = Redis.from_url(redis_url)
queue = rq.Queue("pipelines", connection=redis_conn)

class JobRequest(BaseModel):
    pipeline_uuid: str

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_job(job: JobRequest):
    # Enqueue the job to the ingest worker
    rq_job = queue.enqueue("ingest_worker.process_pipeline", job.pipeline_uuid)
    # Notify websockets
    r = await aioredis.from_url(redis_url, decode_responses=True)
    await r.publish("ws_broadcast", "refresh")
    await r.close()
    return {"job_id": rq_job.get_id(), "status": "queued"}
