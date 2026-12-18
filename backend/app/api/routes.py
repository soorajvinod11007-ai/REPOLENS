import asyncio
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import SessionLocal, get_db
from app.models.repository import (
    Repository,
    SearchExecution,
    SearchHistory,
    SearchQuery,
    SearchResult,
)
from app.ranking.analyzer import compute_health_indicators
from app.schemas.api import (
    CompareItemOut,
    CompareResponse,
    RepositoryOut,
    SearchCreateRequest,
    SearchHistorySummary,
    SearchResultItemOut,
    SearchStatusResponse,
    TrendingItemOut,
    TrendingResponse,
)
from app.search.orchestrator import (
    SearchOrchestrator,
    request_search_cancellation,
    upsert_repository_from_github,
)
from app.services.github_client import GitHubAPIError, GitHubClient
from app.trending.service import get_trending_coverage, get_trending_repositories

router = APIRouter(prefix="/api")

_github_client = GitHubClient()


def get_github_client() -> GitHubClient:
    return _github_client


async def _run_search_background(search_id: str) -> None:
    db = SessionLocal()
    try:
        orchestrator = SearchOrchestrator(github_client=get_github_client())
        await orchestrator.execute_search(db, search_id)
    finally:
        db.close()


@router.get("/health")
def health_check():
    settings = get_settings()
    return {
        "status": "ok",
        "app": settings.app_name,
        "github_token_configured": bool(settings.github_token),
    }


@router.get("/rate-limit")
async def rate_limit_status(client: GitHubClient = Depends(get_github_client)):
    try:
        data = await client.get_rate_limit()
        resources = data.get("resources", {})
        return {
            "core": resources.get("core", {}),
            "search": resources.get("search", {}),
            "authenticated": bool(get_settings().github_token),
        }
    except GitHubAPIError as exc:
        raise HTTPException(status_code=exc.status_code or 502, detail=str(exc))


@router.post("/search", status_code=202)
async def create_search(
    payload: SearchCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    client: GitHubClient = Depends(get_github_client),
):
    orchestrator = SearchOrchestrator(github_client=client)
    record = orchestrator.create_search_record(
        db=db,
        user_query=payload.query.strip(),
        language_filter=payload.language,
        min_stars=payload.min_stars,
        include_archived=payload.include_archived,
        ranking_mode=payload.ranking_mode,
    )
    background_tasks.add_task(_run_search_background, record.id)
    return {"search_id": record.id, "status": record.status}


@router.get("/search/history", response_model=list[SearchHistorySummary])
def list_search_history(
    limit: int = Query(default=15, ge=1, le=50),
    db: Session = Depends(get_db),
):
    return (
        db.query(SearchHistory)
        .order_by(SearchHistory.created_at.desc())
        .limit(limit)
        .all()
    )


@router.get("/search/{search_id}", response_model=SearchStatusResponse)
def get_search_status(
    search_id: str,
    sort: str = Query(default="best_match", pattern="^(best_match|most_starred|recently_active)$"),
    language: str | None = Query(default=None),
    min_stars: int | None = Query(default=None, ge=0),
    include_archived: bool = Query(default=True),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    record = db.query(SearchHistory).filter(SearchHistory.id == search_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Search not found")

    queries = db.query(SearchQuery).filter(SearchQuery.search_id == search_id).all()
    executions = db.query(SearchExecution).filter(SearchExecution.search_id == search_id).all()

    q = (
        db.query(SearchResult, Repository)
        .join(Repository, SearchResult.repository_id == Repository.id)
        .filter(SearchResult.search_id == search_id)
    )
    if language:
        q = q.filter(Repository.language.ilike(language))
    if min_stars is not None:
        q = q.filter(Repository.stars_count >= min_stars)
    if not include_archived:
        q = q.filter(Repository.is_archived.is_(False))

    if sort == "most_starred":
        q = q.order_by(Repository.stars_count.desc())
    elif sort == "recently_active":
        q = q.order_by(Repository.github_pushed_at.desc().nullslast())
    else:
        q = q.order_by(SearchResult.relevance_score.desc(), Repository.stars_count.desc())

    total_filtered = q.count()
    rows = q.offset((page - 1) * per_page).limit(per_page).all()

    results_out = [
        SearchResultItemOut(
            repository=RepositoryOut.model_validate(repo),
            matched_queries=sr.matched_queries,
            relevance_score=sr.relevance_score,
            score_breakdown=sr.score_breakdown,
            explanation=sr.explanation,
            health_indicators=sr.health_indicators,
        )
        for sr, repo in rows
    ]

    return SearchStatusResponse(
        id=record.id,
        user_query=record.user_query,
        status=record.status,
        language_filter=record.language_filter,
        min_stars=record.min_stars,
        include_archived=record.include_archived,
        ranking_mode=record.ranking_mode,
        queries_generated=record.queries_generated,
        queries_completed=record.queries_completed,
        pages_retrieved=record.pages_retrieved,
        results_collected=record.results_collected,
        duplicates_removed=record.duplicates_removed,
        unique_repos_found=record.unique_repos_found,
        incomplete_searches=record.incomplete_searches,
        failed_requests=record.failed_requests,
        rate_limit_delays=record.rate_limit_delays,
        current_activity=record.current_activity,
        error_message=record.error_message,
        created_at=record.created_at,
        completed_at=record.completed_at,
        queries=queries,
        executions=executions,
        results=results_out,
        total_filtered_results=total_filtered,
    )


@router.post("/search/{search_id}/cancel")
def cancel_search(search_id: str, db: Session = Depends(get_db)):
    record = db.query(SearchHistory).filter(SearchHistory.id == search_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Search not found")
    request_search_cancellation(search_id)
    return {"search_id": search_id, "cancellation_requested": True}


@router.get("/repositories/{owner}/{repo_name}")
async def get_repository_details(
    owner: str,
    repo_name: str,
    refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
    client: GitHubClient = Depends(get_github_client),
):
    full_name = f"{owner}/{repo_name}"
    repo = db.query(Repository).filter(func.lower(Repository.full_name) == full_name.lower()).first()

    if repo is None or refresh or repo.readme_excerpt is None:
        try:
            gh_data = await client.get_repository(owner, repo_name)
            readme_text = await client.get_readme_text(owner, repo_name)
            repo = upsert_repository_from_github(db, gh_data, readme_text=readme_text)
            db.commit()
            db.refresh(repo)
        except GitHubAPIError as exc:
            if repo is None:
                raise HTTPException(status_code=exc.status_code or 502, detail=str(exc))

    health = compute_health_indicators(
        {
            "is_archived": repo.is_archived,
            "is_fork": repo.is_fork,
            "license_name": repo.license_name,
            "github_pushed_at": repo.github_pushed_at,
            "stars_count": repo.stars_count,
            "has_readme": repo.has_readme,
        },
        readme_text=repo.readme_excerpt,
    )
    return {
        "repository": RepositoryOut.model_validate(repo),
        "health_indicators": health,
    }


@router.get("/trending", response_model=TrendingResponse)
def trending_repositories(
    period: str = Query(default="all_time", pattern="^(daily|weekly|monthly|all_time)$"),
    language: str | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    items = get_trending_repositories(db, period=period, language=language, limit=limit)
    coverage = get_trending_coverage(db)
    return TrendingResponse(
        period=period,
        tracked_repositories=coverage["tracked_repositories"],
        total_snapshots=coverage["total_snapshots"],
        items=[
            TrendingItemOut(
                repository=RepositoryOut.model_validate(i["repository"]),
                star_growth=i["star_growth"],
                growth_percentage=i["growth_percentage"],
                has_sufficient_history=i["has_sufficient_history"],
                baseline_observed_at=i["baseline_observed_at"],
            )
            for i in items
        ],
    )


@router.get("/trending/coverage")
def trending_coverage(db: Session = Depends(get_db)):
    return get_trending_coverage(db)


@router.get("/compare", response_model=CompareResponse)
async def compare_repositories(
    repos: str = Query(..., description="Comma-separated owner/repo list (up to 3)"),
    db: Session = Depends(get_db),
    client: GitHubClient = Depends(get_github_client),
):
    names = [r.strip() for r in repos.split(",") if r.strip()][:3]
    if not names:
        raise HTTPException(status_code=400, detail="Provide at least one owner/repo")

    items: list[CompareItemOut] = []
    now = datetime.now(timezone.utc)
    for full_name in names:
        if "/" not in full_name:
            raise HTTPException(status_code=400, detail=f"Invalid repository format: {full_name}")
        owner, repo_name = full_name.split("/", 1)
        repo = db.query(Repository).filter(func.lower(Repository.full_name) == full_name.lower()).first()
        if repo is None:
            try:
                gh_data = await client.get_repository(owner, repo_name)
                repo = upsert_repository_from_github(db, gh_data)
                db.commit()
                db.refresh(repo)
            except GitHubAPIError as exc:
                raise HTTPException(status_code=exc.status_code or 404, detail=f"{full_name}: {exc}")

        age_days = None
        if repo.github_created_at:
            created = repo.github_created_at
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            age_days = (now - created).days

        health = compute_health_indicators(
            {
                "is_archived": repo.is_archived,
                "is_fork": repo.is_fork,
                "license_name": repo.license_name,
                "github_pushed_at": repo.github_pushed_at,
                "stars_count": repo.stars_count,
                "has_readme": repo.has_readme,
            },
            readme_text=repo.readme_excerpt,
        )
        items.append(
            CompareItemOut(
                repository=RepositoryOut.model_validate(repo),
                health_indicators=health,
                project_age_days=age_days,
            )
        )

    return CompareResponse(items=items)


@router.get("/languages")
def popular_languages(db: Session = Depends(get_db)):
    rows = (
        db.query(Repository.language, func.count(Repository.id).label("count"))
        .filter(Repository.language.isnot(None))
        .group_by(Repository.language)
        .order_by(func.count(Repository.id).desc())
        .limit(12)
        .all()
    )
    return [{"language": lang, "count": count} for lang, count in rows]

