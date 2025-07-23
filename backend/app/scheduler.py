import os
from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import sessionmaker
from redis import Redis
import rq
from app.db import engine
from app.models_pipelines import Pipeline

# Set up Redis connection and RQ queue
redis_url = os.getenv("REDIS_URL", "redis://localhost:6380/0")
redis_conn = Redis.from_url(redis_url)
queue = rq.Queue("pipelines", connection=redis_conn)

# Set up SQLAlchemy session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Scheduled job: enqueue all recurring pipelines
def enqueue_recurring_pipelines():
    db = SessionLocal()
    try:
        pipelines = db.query(Pipeline).filter_by(recurring=True, archived=False).all()
        for pipeline in pipelines:
            queue.enqueue("ingest_worker.process_pipeline", pipeline.pipeline_uuid)
    finally:
        db.close()

# Scheduler setup
scheduler = BackgroundScheduler()
scheduler.add_job(enqueue_recurring_pipelines, "interval", minutes=5)

def start_scheduler():
    scheduler.start()
