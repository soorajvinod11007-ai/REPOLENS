import asyncio
import base64
import logging
import random
import time
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

GITHUB_API_BASE = "https://api.github.com"


class GitHubAPIError(Exception):
    def __init__(self, message: str, status_code: int | None = None, is_rate_limit: bool = False):
        super().__init__(message)
        self.status_code = status_code
        self.is_rate_limit = is_rate_limit


@dataclass
class RateLimitState:
    limit: int | None = None
    remaining: int | None = None
    reset_at: int | None = None
    last_updated: float = 0.0


class _TTLCache:
    def __init__(self, ttl_seconds: int = 300):
        self.ttl_seconds = ttl_seconds
        self._store: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if not entry:
            return None
        expires_at, value = entry
        if time.monotonic() > expires_at:
            self._store.pop(key, None)
            return None
        return value

    def set(self, key: str, value: Any) -> None:
        if len(self._store) > 500:
            # Evict oldest 100 entries
            oldest = sorted(self._store.items(), key=lambda kv: kv[1][0])[:100]
            for k, _ in oldest:
                self._store.pop(k, None)
        self._store[key] = (time.monotonic() + self.ttl_seconds, value)


class GitHubClient:
    """Centralized, rate-limit-aware GitHub REST API client."""

    def __init__(
        self,
        token: str | None = None,
        timeout: float | None = None,
        max_concurrency: int | None = None,
        cache_ttl: int | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        settings = get_settings()
        self._token = token if token is not None else settings.github_token
        self._timeout = timeout if timeout is not None else settings.github_request_timeout
        self._semaphore = asyncio.Semaphore(max_concurrency or settings.github_max_concurrency)
        self._cache = _TTLCache(ttl_seconds=cache_ttl if cache_ttl is not None else settings.search_cache_ttl_seconds)
        self._inflight: dict[str, asyncio.Task[Any]] = {}
        self._transport = transport
        self.rate_limit = RateLimitState()
        self.rate_limit_delays_count = 0

    def _build_headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "RepoLens/1.0",
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        return headers

    def _update_rate_limit(self, headers: httpx.Headers) -> None:
        if "x-ratelimit-limit" in headers:
            try:
                self.rate_limit.limit = int(headers["x-ratelimit-limit"])
            except ValueError:
                pass
        if "x-ratelimit-remaining" in headers:
            try:
                self.rate_limit.remaining = int(headers["x-ratelimit-remaining"])
            except ValueError:
                pass
        if "x-ratelimit-reset" in headers:
            try:
                self.rate_limit.reset_at = int(headers["x-ratelimit-reset"])
            except ValueError:
                pass
        self.rate_limit.last_updated = time.time()

    async def _request_json(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        use_cache: bool = True,
        max_retries: int = 3,
    ) -> Any:
        param_key = "&".join(f"{k}={v}" for k, v in sorted((params or {}).items()))
        cache_key = f"{method}:{path}?{param_key}"

        if use_cache:
            cached = self._cache.get(cache_key)
            if cached is not None:
                return cached

        # Deduplicate identical in-flight requests
        if cache_key in self._inflight:
            return await self._inflight[cache_key]

        async def _execute() -> Any:
            async with self._semaphore:
                async with httpx.AsyncClient(
                    base_url=GITHUB_API_BASE,
                    headers=self._build_headers(),
                    timeout=self._timeout,
                    transport=self._transport,
                ) as client:
                    last_exc: Exception | None = None
                    for attempt in range(max_retries + 1):
                        try:
                            resp = await client.request(method, path, params=params)
                            self._update_rate_limit(resp.headers)

                            if resp.status_code == 200:
                                data = resp.json()
                                if use_cache:
                                    self._cache.set(cache_key, data)
                                return data

                            if resp.status_code in (403, 429):
                                is_rate_limited = (
                                    resp.status_code == 429
                                    or resp.headers.get("x-ratelimit-remaining") == "0"
                                    or "rate limit" in resp.text.lower()
                                )
                                if is_rate_limited and attempt < max_retries:
                                    retry_after = resp.headers.get("retry-after")
                                    if retry_after and retry_after.isdigit():
                                        delay = min(float(retry_after), 10.0)
                                    else:
                                        delay = min((2**attempt) + random.uniform(0.1, 0.6), 8.0)
                                    self.rate_limit_delays_count += 1
                                    logger.warning("GitHub rate limit hit; backing off %.2fs", delay)
                                    await asyncio.sleep(delay)
                                    continue
                                raise GitHubAPIError(
                                    "GitHub API rate limit exceeded. Configure GITHUB_TOKEN or retry later.",
                                    status_code=resp.status_code,
                                    is_rate_limit=True,
                                )

                            if resp.status_code >= 500 and attempt < max_retries:
                                delay = (2**attempt) + random.uniform(0.1, 0.5)
                                await asyncio.sleep(delay)
                                continue

                            if resp.status_code == 404:
                                raise GitHubAPIError("Resource not found on GitHub.", status_code=404)

                            if resp.status_code == 422:
                                raise GitHubAPIError(
                                    "GitHub search query validation failed (422).",
                                    status_code=422,
                                )

                            raise GitHubAPIError(
                                f"GitHub API returned status {resp.status_code}",
                                status_code=resp.status_code,
                            )
                        except (httpx.TimeoutException, httpx.NetworkError) as exc:
                            last_exc = exc
                            if attempt < max_retries:
                                delay = (2**attempt) + random.uniform(0.1, 0.5)
                                await asyncio.sleep(delay)
                                continue
                            raise GitHubAPIError(f"Network error contacting GitHub: {exc}") from exc

                    raise GitHubAPIError(f"GitHub request failed: {last_exc}")

        task = asyncio.create_task(_execute())
        self._inflight[cache_key] = task
        try:
            return await task
        finally:
            self._inflight.pop(cache_key, None)

    async def search_repositories(
        self,
        query: str,
        sort: str | None = None,
        order: str = "desc",
        per_page: int = 30,
        page: int = 1,
    ) -> dict[str, Any]:
        per_page = max(1, min(per_page, 100))
        if page * per_page > 1000:
            raise GitHubAPIError("GitHub Search API cannot retrieve beyond 1,000 results.", status_code=422)

        params: dict[str, Any] = {
            "q": query,
            "per_page": per_page,
            "page": page,
        }
        if sort:
            params["sort"] = sort
            params["order"] = order

        return await self._request_json("GET", "/search/repositories", params=params)

    async def get_repository(self, owner: str, repo: str) -> dict[str, Any]:
        return await self._request_json("GET", f"/repos/{owner}/{repo}")

    async def get_readme_text(self, owner: str, repo: str) -> str | None:
        try:
            data = await self._request_json("GET", f"/repos/{owner}/{repo}/readme")
            content = data.get("content")
            encoding = data.get("encoding", "base64")
            if content and encoding == "base64":
                return base64.b64decode(content).decode("utf-8", errors="replace")
            return None
        except GitHubAPIError as exc:
            if exc.status_code == 404:
                return None
            raise

    async def get_rate_limit(self) -> dict[str, Any]:
        return await self._request_json("GET", "/rate_limit", use_cache=False)

