from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models.repository import Repository, RepositorySnapshot


def _ensure_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def compute_star_growth(current_stars: int, previous_stars: int) -> tuple[int, float | None]:
    growth = current_stars - previous_stars
    if previous_stars <= 0:
        return growth, None
    pct = round((growth / previous_stars) * 100.0, 2)
    return growth, pct


def get_trending_repositories(
    db: Session,
    period: str = "all_time",
    language: str | None = None,
    limit: int = 30,
) -> list[dict[str, Any]]:
    query = db.query(Repository)
    if language:
        query = query.filter(Repository.language.ilike(language))

    if period == "all_time":
        repos = query.order_by(Repository.stars_count.desc()).limit(limit).all()
        return [
            {
                "repository": r,
                "star_growth": None,
                "growth_percentage": None,
                "has_sufficient_history": True,
                "baseline_observed_at": None,
            }
            for r in repos
        ]

    interval_days = {"daily": 1, "weekly": 7, "monthly": 30}.get(period, 7)
    cutoff = datetime.now(timezone.utc) - timedelta(days=interval_days)

    repos = query.all()
    ranked: list[dict[str, Any]] = []

    for r in repos:
        # Find earliest snapshot at or before cutoff, or oldest snapshot if within tolerance
        snaps = (
            db.query(RepositorySnapshot)
            .filter(RepositorySnapshot.repository_id == r.id)
            .order_by(RepositorySnapshot.observed_at.asc())
            .all()
        )
        if not snaps:
            continue

        baseline = None
        for s in snaps:
            if _ensure_utc(s.observed_at) <= cutoff:
                baseline = s
            else:
                break

        if baseline is None:
            # Insufficient history to cover the requested interval
            continue

        growth, pct = compute_star_growth(r.stars_count, baseline.stars_count)
        ranked.append(
            {
                "repository": r,
                "star_growth": growth,
                "growth_percentage": pct,
                "has_sufficient_history": True,
                "baseline_observed_at": baseline.observed_at,
            }
        )

    ranked.sort(key=lambda item: (item["star_growth"] or 0, item["repository"].stars_count), reverse=True)
    return ranked[:limit]


def get_trending_coverage(db: Session) -> dict[str, int]:
    tracked = db.query(Repository).count()
    snapshots = db.query(RepositorySnapshot).count()
    return {
        "tracked_repositories": tracked,
        "total_snapshots": snapshots,
    }

