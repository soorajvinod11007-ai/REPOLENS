import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import get_github_client, router
from app.core.config import get_settings
from app.database.session import Base, SessionLocal, engine
from app.models.repository import Repository
from app.search.orchestrator import upsert_repository_from_github
from app.services.github_client import GitHubAPIError

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def _snapshot_refresh_loop():
    settings = get_settings()
    interval = max(10, settings.trending_refresh_interval_minutes) * 60
    while True:
        await asyncio.sleep(interval)
        db = SessionLocal()
        try:
            client = get_github_client()
            repos = db.query(Repository).order_by(Repository.last_synced_at.asc()).limit(10).all()
            for r in repos:
                try:
                    data = await client.get_repository(r.owner, r.name)
                    upsert_repository_from_github(db, data)
                    db.commit()
                except GitHubAPIError as exc:
                    logger.warning("Snapshot refresh skipped for %s: %s", r.full_name, exc)
                    if exc.is_rate_limit:
                        break
        except Exception as exc:
            logger.error("Snapshot refresh loop error: %s", exc)
        finally:
            db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    task = asyncio.create_task(_snapshot_refresh_loop())
    try:
        yield
    finally:
        task.cancel()


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="GitHub Repository Intelligence, Discovery & Ranking Platform",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled server error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred."},
    )


app.include_router(router)

