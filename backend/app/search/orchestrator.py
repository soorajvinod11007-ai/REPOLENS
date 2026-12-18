import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models.repository import (
    Repository,
    RepositorySnapshot,
    SearchExecution,
    SearchHistory,
    SearchQuery,
    SearchResult,
)
from app.ranking.analyzer import compute_health_indicators, _parse_dt, score_repository
from app.search.query_expander import ExpandedQuery, QueryExpander
from app.services.github_client import GitHubAPIError, GitHubClient

logger = logging.getLogger(__name__)

# Active cancellation flags by search_id
_CANCELLED_SEARCHES: set[str] = set()


def request_search_cancellation(search_id: str) -> None:
    _CANCELLED_SEARCHES.add(search_id)


def is_search_cancelled(search_id: str) -> bool:
    return search_id in _CANCELLED_SEARCHES


def clear_search_cancellation(search_id: str) -> None:
    _CANCELLED_SEARCHES.discard(search_id)


def upsert_repository_from_github(db: Session, item: dict[str, Any], readme_text: str | None = None) -> Repository:
    github_id = item["id"]
    repo = db.query(Repository).filter(Repository.github_id == github_id).first()
    owner_login = (item.get("owner") or {}).get("login") or item["full_name"].split("/")[0]
    license_info = item.get("license") or {}
    license_name = license_info.get("name")
    license_spdx = license_info.get("spdx_id")

    if repo is None:
        repo = Repository(
            github_id=github_id,
            full_name=item["full_name"],
            owner=owner_login,
            name=item["name"],
            html_url=item["html_url"],
        )
        db.add(repo)

    repo.full_name = item["full_name"]
    repo.owner = owner_login
    repo.name = item["name"]
    repo.description = item.get("description")
    repo.html_url = item["html_url"]
    repo.homepage_url = item.get("homepage") or None
    repo.language = item.get("language")
    repo.topics = item.get("topics") or []
    repo.stars_count = item.get("stargazers_count", 0) or 0
    repo.forks_count = item.get("forks_count", 0) or 0
    repo.open_issues_count = item.get("open_issues_count", 0) or 0
    repo.watchers_count = item.get("watchers_count", 0) or 0
    repo.default_branch = item.get("default_branch")
    repo.license_name = license_name
    repo.license_spdx = license_spdx
    repo.is_archived = bool(item.get("archived", False))
    repo.is_fork = bool(item.get("fork", False))
    if readme_text is not None:
        repo.has_readme = True
        repo.readme_excerpt = readme_text[:1500]
    repo.github_created_at = _parse_dt(item.get("created_at"))
    repo.github_updated_at = _parse_dt(item.get("updated_at"))
    repo.github_pushed_at = _parse_dt(item.get("pushed_at"))
    repo.last_synced_at = datetime.now(timezone.utc)

    db.flush()

    # Record a snapshot if none recorded in the last 30 minutes
    latest_snap = (
        db.query(RepositorySnapshot)
        .filter(RepositorySnapshot.repository_id == repo.id)
        .order_by(RepositorySnapshot.observed_at.desc())
        .first()
    )
    now = datetime.now(timezone.utc)
    should_snap = latest_snap is None
    if latest_snap is not None:
        obs = latest_snap.observed_at
        if obs.tzinfo is None:
            obs = obs.replace(tzinfo=timezone.utc)
        if (now - obs).total_seconds() >= 1800:
            should_snap = True

    if should_snap:
        db.add(
            RepositorySnapshot(
                repository_id=repo.id,
                observed_at=now,
                stars_count=repo.stars_count,
                forks_count=repo.forks_count,
            )
        )

    return repo


class SearchOrchestrator:
    def __init__(self, github_client: GitHubClient, expander: QueryExpander | None = None):
        self.github = github_client
        self.expander = expander or QueryExpander()

    def create_search_record(
        self,
        db: Session,
        user_query: str,
        language_filter: str | None = None,
        min_stars: int | None = None,
        include_archived: bool = False,
        ranking_mode: str = "best_match",
    ) -> SearchHistory:
        search_id = str(uuid.uuid4())
        expanded = self.expander.expand(
            user_query=user_query,
            language_filter=language_filter,
            min_stars=min_stars,
            include_archived=include_archived,
        )
        record = SearchHistory(
            id=search_id,
            user_query=user_query,
            status="running",
            language_filter=language_filter,
            min_stars=min_stars,
            include_archived=include_archived,
            ranking_mode=ranking_mode,
            queries_generated=len(expanded),
            current_activity="Expanding search queries",
        )
        db.add(record)
        for eq in expanded:
            db.add(
                SearchQuery(
                    search_id=search_id,
                    query_text=eq.query_text,
                    rationale=eq.rationale,
                    is_adaptive=eq.is_adaptive,
                )
            )
        db.commit()
        db.refresh(record)
        return record

    async def execute_search(
        self,
        db: Session,
        search_id: str,
        max_pages_per_query: int = 2,
        per_page: int = 30,
    ) -> SearchHistory:
        record = db.query(SearchHistory).filter(SearchHistory.id == search_id).first()
        if record is None:
            raise ValueError(f"Search {search_id} not found")

        queries = db.query(SearchQuery).filter(SearchQuery.search_id == search_id).all()
        keywords, detected_langs = self.expander.extract_keywords(record.user_query)
        preferred_lang = record.language_filter or (detected_langs[0] if detected_langs else None)

        deduped_items: dict[int, dict[str, Any]] = {}
        matched_queries_map: dict[int, list[str]] = {}
        results_collected = 0
        pages_retrieved = 0
        incomplete_searches = 0
        failed_requests = 0
        initial_delays = self.github.rate_limit_delays_count
        hit_ceiling_queries: list[str] = []

        async def _run_query(q_text: str) -> None:
            nonlocal results_collected, pages_retrieved, incomplete_searches, failed_requests
            if is_search_cancelled(search_id):
                return

            record.current_activity = f"Searching GitHub: {q_text[:80]}"
            db.commit()

            q_pages = 0
            q_items = 0
            q_total = 0
            q_incomplete = False
            q_ceiling = False
            q_error: str | None = None
            q_status = "completed"

            for page in range(1, max_pages_per_query + 1):
                if is_search_cancelled(search_id):
                    q_status = "partial"
                    break
                if page * per_page > 1000:
                    q_ceiling = True
                    break

                try:
                    data = await self.github.search_repositories(
                        query=q_text,
                        per_page=per_page,
                        page=page,
                    )
                    pages_retrieved += 1
                    q_pages += 1
                    q_total = data.get("total_count", 0) or 0
                    if q_total > 1000:
                        q_ceiling = True
                        hit_ceiling_queries.append(q_text)
                    if data.get("incomplete_results"):
                        q_incomplete = True
                        incomplete_searches += 1

                    items = data.get("items") or []
                    for item in items:
                        results_collected += 1
                        q_items += 1
                        gid = item["id"]
                        if gid not in deduped_items:
                            deduped_items[gid] = item
                            matched_queries_map[gid] = [q_text]
                        elif q_text not in matched_queries_map[gid]:
                            matched_queries_map[gid].append(q_text)

                    if len(items) < per_page:
                        break
                except GitHubAPIError as exc:
                    failed_requests += 1
                    q_error = str(exc)
                    q_status = "partial" if q_pages > 0 else "failed"
                    break

            if q_incomplete and q_status == "completed":
                q_status = "partial"

            db.add(
                SearchExecution(
                    search_id=search_id,
                    query_text=q_text,
                    status=q_status,
                    pages_fetched=q_pages,
                    items_returned=q_items,
                    total_count_reported=q_total,
                    incomplete_results=q_incomplete,
                    hit_result_ceiling=q_ceiling,
                    rate_limit_delays=max(0, self.github.rate_limit_delays_count - initial_delays),
                    error_message=q_error,
                )
            )
            record.queries_completed += 1
            db.commit()

        for q in queries:
            if is_search_cancelled(search_id):
                break
            await _run_query(q.query_text)

        # Adaptive expansion if ceiling hit and not cancelled
        if hit_ceiling_queries and not is_search_cancelled(search_id):
            adaptive = self.expander.generate_adaptive_queries(
                record.user_query,
                [q.query_text for q in queries],
                language_filter=record.language_filter,
            )
            for aq in adaptive:
                db.add(
                    SearchQuery(
                        search_id=search_id,
                        query_text=aq.query_text,
                        rationale=aq.rationale,
                        is_adaptive=True,
                    )
                )
                record.queries_generated += 1
                db.commit()
                await _run_query(aq.query_text)

        # Persist deduplicated repositories & score them
        record.current_activity = "Analysing and ranking discovered repositories"
        db.commit()

        total_q_count = max(1, record.queries_generated)
        for gid, item in deduped_items.items():
            repo = upsert_repository_from_github(db, item)
            matched = matched_queries_map.get(gid, [])
            score, breakdown, explanation = score_repository(
                repo=item,
                keywords=keywords,
                matched_queries_count=len(matched),
                total_queries_count=total_q_count,
                preferred_language=preferred_lang,
            )
            health = compute_health_indicators(item)
            db.add(
                SearchResult(
                    search_id=search_id,
                    repository_id=repo.id,
                    matched_queries=matched,
                    relevance_score=score,
                    score_breakdown=breakdown,
                    explanation=explanation,
                    health_indicators=health,
                )
            )

        unique_count = len(deduped_items)
        record.pages_retrieved = pages_retrieved
        record.results_collected = results_collected
        record.unique_repos_found = unique_count
        record.duplicates_removed = max(0, results_collected - unique_count)
        record.incomplete_searches = incomplete_searches
        record.failed_requests = failed_requests
        record.rate_limit_delays = max(0, self.github.rate_limit_delays_count - initial_delays)
        record.completed_at = datetime.now(timezone.utc)

        if is_search_cancelled(search_id):
            record.status = "cancelled"
            record.current_activity = "Search cancelled by user"
            clear_search_cancellation(search_id)
        elif failed_requests > 0 and unique_count == 0:
            record.status = "failed"
            record.current_activity = "Search failed"
        else:
            record.status = "completed"
            record.current_activity = "Completed"

        db.commit()
        db.refresh(record)
        return record

