from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class SearchCreateRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=500)
    language: str | None = Field(default=None, max_length=64)
    min_stars: int | None = Field(default=None, ge=0)
    include_archived: bool = False
    ranking_mode: str = Field(default="best_match", pattern="^(best_match|most_starred|recently_active)$")


class RepositoryOut(BaseModel):
    id: int
    github_id: int
    full_name: str
    owner: str
    name: str
    description: str | None = None
    html_url: str
    homepage_url: str | None = None
    language: str | None = None
    topics: list[str] = []
    stars_count: int
    forks_count: int
    open_issues_count: int
    watchers_count: int
    default_branch: str | None = None
    license_name: str | None = None
    license_spdx: str | None = None
    is_archived: bool
    is_fork: bool
    has_readme: bool | None = None
    readme_excerpt: str | None = None
    github_created_at: datetime | None = None
    github_updated_at: datetime | None = None
    github_pushed_at: datetime | None = None
    last_synced_at: datetime

    model_config = {"from_attributes": True}


class SearchResultItemOut(BaseModel):
    repository: RepositoryOut
    matched_queries: list[str]
    relevance_score: float
    score_breakdown: dict[str, float]
    explanation: str
    health_indicators: list[str]


class SearchQueryOut(BaseModel):
    query_text: str
    rationale: str | None = None
    is_adaptive: bool

    model_config = {"from_attributes": True}


class SearchExecutionOut(BaseModel):
    query_text: str
    status: str
    pages_fetched: int
    items_returned: int
    total_count_reported: int
    incomplete_results: bool
    hit_result_ceiling: bool
    rate_limit_delays: int
    error_message: str | None = None

    model_config = {"from_attributes": True}


class SearchStatusResponse(BaseModel):
    id: str
    user_query: str
    status: str
    language_filter: str | None = None
    min_stars: int | None = None
    include_archived: bool
    ranking_mode: str
    queries_generated: int
    queries_completed: int
    pages_retrieved: int
    results_collected: int
    duplicates_removed: int
    unique_repos_found: int
    incomplete_searches: int
    failed_requests: int
    rate_limit_delays: int
    current_activity: str | None = None
    error_message: str | None = None
    created_at: datetime
    completed_at: datetime | None = None
    queries: list[SearchQueryOut] = []
    executions: list[SearchExecutionOut] = []
    results: list[SearchResultItemOut] = []
    total_filtered_results: int = 0


class SearchHistorySummary(BaseModel):
    id: str
    user_query: str
    status: str
    unique_repos_found: int
    created_at: datetime

    model_config = {"from_attributes": True}


class TrendingItemOut(BaseModel):
    repository: RepositoryOut
    star_growth: int | None = None
    growth_percentage: float | None = None
    has_sufficient_history: bool
    baseline_observed_at: datetime | None = None


class TrendingResponse(BaseModel):
    period: str
    tracked_repositories: int
    total_snapshots: int
    items: list[TrendingItemOut]


class CompareItemOut(BaseModel):
    repository: RepositoryOut
    health_indicators: list[str]
    project_age_days: int | None = None


class CompareResponse(BaseModel):
    items: list[CompareItemOut]

