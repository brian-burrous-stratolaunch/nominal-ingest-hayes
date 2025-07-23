# Backend for Nominal Ingest App

This is the FastAPI backend for the Nominal Ingest App. It will include:
- FastAPI, Pydantic, Uvicorn, SQLAlchemy, prometheus_client
- ENV-based configuration
- REST endpoints for pipelines, jobs, asset_types, dataset_types, metrics
- Redis integration for job queue and WebSocket
- PostgreSQL for persistent storage

## Setup
1. Install [uv](https://github.com/astral-sh/uv) (if not already):
   ```
   pip install uv
   ```
2. Install dependencies and create a virtual environment:
   ```
   uv venv
   uv pip install -r requirements.txt
   ```
3. Activate the environment:
   ```
   # Windows
   .venv\Scripts\activate
   # Linux/macOS
   source .venv/bin/activate
   ```
4. Create a `.env` file in the backend directory with the following content:
   ```env
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/postgres
   REDIS_URL=redis://localhost:6380/0
   ```
5. Run the app:
   ```
   uvicorn app.main:app --reload
   ```

## Structure
- `app/` - FastAPI application code
- `tests/` - Backend tests
- `requirements.txt` - Python dependencies
