
# Nominal Ingest App Monorepo

This monorepo contains all code and configuration for the Nominal Ingest App platform:

- **frontend/**: React + Vite + TypeScript + MaterialUI web app
- **backend/**: FastAPI API, SQLAlchemy ORM, Prometheus metrics, Redis pub/sub, PostgreSQL database
- **docker/**: Docker Compose and containerization for all services (backend, frontend, db, redis, nginx, prometheus)
- **ingest_agent/**: Python script that processes the Redis job queue and extracts/processes/ingest data into Nominal
- **scripts/**: Python scripts for simple ingest
- **.github/**: Copilot instructions

---

## Bamboo Details
### 0. Docker Compose
All of the docker containers are automatically deployed by Bamboo on moj-hyperdb
### 1. Ingest Service (inactive)
The ingest service is not currently being deployed by Bamboo due to service mounting issues.
When this issue is resolved, the Bamboo plan will automatically update the service, then restart it.

## Restart the Ingest Agent Manually

### 0. Remote into moj-util03 under Influx account
### 1. Stop the debug mode service inside admin powershell (will already be open on machine)
### 2. git pull
### 3. Run "ingest_agent/dist/NominalIngestService.exe debug"

## Quick Start (only if you want your own instance)

### 0. Ingest Agent (Windows Service)
Handles ingestion of data files and parsing utilities.
Located in `ingest_agent/`.
To install and run the agent as a Windows service:
```powershell
cd ingest_agent
python NominalIngestService.py install   # Install the service
python NominalIngestService.py start     # Start the service
python NominalIngestService.py stop      # Stop the service
python NominalIngestService.py remove    # Uninstall the service
# See ingest_agent/README.md for details and options
```

### 1. Frontend
Runs the web UI locally with hot reload.
```sh
cd frontend
npm install
npm run dev
# Visit http://localhost:5173
```

### 2. Backend
Runs the API server locally (requires Python 3.10+).
```sh
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
# Visit http://localhost:8000/docs for API docs
```

### 3. Docker Compose (Full Stack)
Runs all services (frontend, backend, db, redis, prometheus, nginx) in containers.
```sh
docker compose up --build
# Visit http://localhost (nginx reverse proxy)
```

---

## Useful Commands

### Frontend
- `npm run build` – Build for production (output in `dist/`)
- `npm run lint` – Lint code

### Backend
- `pytest` – Run backend tests
- `uvicorn app.main:app --reload` – Start API server with hot reload

### Docker
- `docker compose up --build` – Build and start all services
- `docker compose down` – Stop all services

---

## Environment Variables

See `.env.template` files in each subfolder for configuration options (API URLs, DB connection, etc).

---

## Monitoring & Metrics
- Prometheus and Grafana are included in the Docker Compose stack for monitoring.
- Prometheus config: `docker/prometheus.yml`