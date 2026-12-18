# RepoLens

**GitHub Repository Intelligence, Discovery & Ranking Platform**

RepoLens helps developers discover, analyse, and rank open-source GitHub repositories for their software ideas using multi-query search orchestration, deduplication, repository health analysis, and snapshot-based trending.

## Tech Stack
- **Frontend**: React, TypeScript, Vite, Tailwind CSS, Lucide Icons, React Router, TanStack Query
- **Backend**: Python 3.13, FastAPI, Uvicorn, HTTPX, Pydantic
- **Database**: SQLite + SQLAlchemy 2.x + Alembic migrations (PostgreSQL-compatible)
- **Testing**: Pytest + HTTPX `MockTransport` (backend), Vitest + React Testing Library (frontend)

## Quick Start (Windows PowerShell)

### 1. Backend
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`.

## Environment Configuration
Copy `.env.example` to `.env` in the project root. Optionally set `GITHUB_TOKEN` to increase GitHub API rate limits from 60 req/hr to 5,000 req/hr. Never expose tokens in frontend code.

