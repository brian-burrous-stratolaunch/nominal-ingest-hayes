# Nominal Ingest App Monorepo

This monorepo contains:
- **frontend/**: React + Vite + TypeScript + MaterialUI web app
- **backend/**: FastAPI, SQLAlchemy, Prometheus, Redis, PostgreSQL
- **docker/**: Docker Compose and containerization for all services
- **.github/**: Copilot instructions and CI/CD config

## Quick Start

### Frontend
```
cd frontend
npm install
npm run dev
```

### Backend
```
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Docker Compose
```
docker compose up --build
```

See each subfolder for more details.

