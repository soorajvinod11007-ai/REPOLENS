from datetime import datetime, timezone
from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Repository(Base):
    __tablename__ = "repositories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    github_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    owner: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    html_url: Mapped[str] = mapped_column(String(512), nullable=False)
    homepage_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    language: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    topics: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    stars_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False, index=True)
    forks_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    open_issues_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    watchers_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    default_branch: Mapped[str | None] = mapped_column(String(128), nullable=True)
    license_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    license_spdx: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_fork: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    has_readme: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    readme_excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)
    github_created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    github_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    github_pushed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    snapshots: Mapped[list["RepositorySnapshot"]] = relationship(
        back_populates="repository",
        cascade="all, delete-orphan",
        order_by="RepositorySnapshot.observed_at.desc()",
    )
    search_results: Mapped[list["SearchResult"]] = relationship(
        back_populates="repository",
        cascade="all, delete-orphan",
    )


class RepositorySnapshot(Base):
    __tablename__ = "repository_snapshots"
    __table_args__ = (
        Index("ix_repo_snapshots_repo_time", "repository_id", "observed_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    repository_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("repositories.id", ondelete="CASCADE"),
        nullable=False,
    )
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    stars_count: Mapped[int] = mapped_column(Integer, nullable=False)
    forks_count: Mapped[int] = mapped_column(Integer, nullable=False)

    repository: Mapped["Repository"] = relationship(back_populates="snapshots")


class SearchHistory(Base):
    __tablename__ = "search_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_query: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    language_filter: Mapped[str | None] = mapped_column(String(64), nullable=True)
    min_stars: Mapped[int | None] = mapped_column(Integer, nullable=True)
    include_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ranking_mode: Mapped[str] = mapped_column(String(32), default="best_match", nullable=False)
    queries_generated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    queries_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    pages_retrieved: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    results_collected: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duplicates_removed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unique_repos_found: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    incomplete_searches: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failed_requests: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rate_limit_delays: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    current_activity: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    queries: Mapped[list["SearchQuery"]] = relationship(
        back_populates="search",
        cascade="all, delete-orphan",
    )
    executions: Mapped[list["SearchExecution"]] = relationship(
        back_populates="search",
        cascade="all, delete-orphan",
    )
    results: Mapped[list["SearchResult"]] = relationship(
        back_populates="search",
        cascade="all, delete-orphan",
    )


class SearchQuery(Base):
    __tablename__ = "search_queries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    search_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("search_history.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    query_text: Mapped[str] = mapped_column(String(512), nullable=False)
    rationale: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_adaptive: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    search: Mapped["SearchHistory"] = relationship(back_populates="queries")


class SearchExecution(Base):
    __tablename__ = "search_executions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    search_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("search_history.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    query_text: Mapped[str] = mapped_column(String(512), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # completed, partial, failed
    pages_fetched: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    items_returned: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_count_reported: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    incomplete_results: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hit_result_ceiling: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    rate_limit_delays: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    search: Mapped["SearchHistory"] = relationship(back_populates="executions")


class SearchResult(Base):
    __tablename__ = "search_results"
    __table_args__ = (
        UniqueConstraint("search_id", "repository_id", name="uq_search_result_repo"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    search_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("search_history.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    repository_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("repositories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    matched_queries: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    relevance_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False, index=True)
    score_breakdown: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    health_indicators: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    search: Mapped["SearchHistory"] = relationship(back_populates="results")
    repository: Mapped["Repository"] = relationship(back_populates="search_results")

