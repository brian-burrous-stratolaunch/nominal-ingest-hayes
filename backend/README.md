# Backend for Nominal Ingest App

This is the FastAPI backend for the Nominal Ingest App. It will include:
- FastAPI, Pydantic, Uvicorn, SQLAlchemy, prometheus_client
- ENV-based configuration
- REST endpoints for pipelines, jobs, asset_types, dataset_types, metrics
- Redis integration for job queue and WebSocket
- PostgreSQL for persistent storage

## Setup
1. Create a virtual environment:
   ```
   python -m venv .venv
   ```
2. Activate the environment and install dependencies (to be added in requirements.txt).
3. Configure environment variables for database and Redis URLs.
4. Run the app:
   ```
   uvicorn app.main:app --reload
   ```

## Structure
- `app/` - FastAPI application code
- `tests/` - Backend tests
- `requirements.txt` - Python dependencies
