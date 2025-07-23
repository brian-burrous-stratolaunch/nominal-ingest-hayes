
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi import Request
from contextlib import asynccontextmanager
from prometheus_client import make_asgi_app
import os
from dotenv import load_dotenv

from app.db import Base, engine


from app.routers_pipelines import router as pipelines_router
from app.routers_jobs import router as jobs_router
from app.routers_datasets import router as datasets_router

from app.scheduler import start_scheduler
from app.websocket import router as websocket_router

# Load environment variables from .env file
load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    Base.metadata.create_all(bind=engine)
    start_scheduler()
    yield
    # Shutdown (if needed)

app = FastAPI(title="Nominal Ingest Backend", lifespan=lifespan)

# CORS (adjust origins as needed)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prometheus metrics endpoint
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

# Register routers
app.include_router(pipelines_router)
app.include_router(jobs_router)
app.include_router(datasets_router)
app.include_router(websocket_router)

@app.get("/")
def root():
    return {"status": "Nominal Ingest Backend running"}
