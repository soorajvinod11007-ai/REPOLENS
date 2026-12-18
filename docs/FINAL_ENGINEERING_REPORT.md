# RepoLens — Final Engineering Report

## A. Project Overview
RepoLens is a full-stack GitHub repository discovery, analysis, and ranking platform. It transforms natural-language project descriptions into multiple targeted GitHub REST API queries, deduplicates results by immutable GitHub repository ID, analyses repository health and metadata, ranks results across three modes (`best_match`, `most_starred`, `recently_active`), and tracks repository star snapshots for trending analysis.

**Technology Stack:**
- **Frontend**: React, TypeScript, Vite, Tailwind CSS, Lucide Icons, React Router, TanStack Query
- **Backend**: Python 3.13.15, FastAPI, Uvicorn, HTTPX, Pydantic, Python-dotenv
- **Database**: SQLite, SQLAlchemy 2.0.36, Alembic 1.14.0
- **Testing**: Pytest 8.3.4, Vitest 5.1.2, React Testing Library

## B. Work Completed
- **Backend Core & Database**:
  - `backend/app/core/config.py`: Pydantic settings loading `.env` from project root.
  - `backend/app/database/session.py`: SQLAlchemy 2.x engine and session management with SQLite foreign-key enforcement.
  - `backend/app/models/repository.py`: 6 tables (`repositories`, `repository_snapshots`, `search_history`, `search_queries`, `search_executions`, `search_results`) with indexes and unique constraints.
  - `backend/migrations/versions/4f80a0ee1597_initial_schema.py`: Initial Alembic migration applied to `repolens.db`.
- **GitHub Client & Multi-Query Search**:
  - `backend/app/services/github_client.py`: Centralized `HTTPX` client with rate-limit header inspection, `429`/`403` exponential backoff with jitter, bounded concurrency, TTL caching, and in-flight request deduplication.
  - `backend/app/search/query_expander.py`: Deterministic keyword extraction, synonym/domain expansion, and adaptive narrowing queries.
  - `backend/app/search/orchestrator.py`: Multi-query orchestration, pagination (respecting 1,000-result ceiling), deduplication by `github_id`, cancellation support, and coverage tracking.
- **Ranking, Trending & API**:
  - `backend/app/ranking/analyzer.py`: 6-factor `best_match` scoring (40% search relevance, 20% tech match, 15% maintenance, 10% docs, 10% licence, 5% adoption) + health indicators.
  - `backend/app/trending/service.py`: Snapshot-based star growth (`daily`, `weekly`, `monthly`, `all_time`) with strict interval-coverage checks.
  - `backend/app/api/routes.py` & `backend/app/main.py`: FastAPI endpoints (`/api/health`, `/api/rate-limit`, `/api/search`, `/api/search/{id}`, `/api/search/{id}/cancel`, `/api/search/history`, `/api/repositories/{owner}/{repo}`, `/api/trending`, `/api/trending/coverage`, `/api/compare`, `/api/languages`) + background snapshot refresh loop.
- **Frontend**:
  - `frontend/src/components/Layout.tsx`, `RepoCard.tsx`, `CompareContext.tsx`
  - `frontend/src/pages/DashboardPage.tsx`, `SmartSearchPage.tsx`, `SearchResultsPage.tsx`, `RepoDetailPage.tsx`, `TrendingPage.tsx`, `ComparePage.tsx`, `SettingsPage.tsx`

## C. GitHub API Integration
- **Endpoints Used**: `GET /search/repositories`, `GET /repos/{owner}/{repo}`, `GET /repos/{owner}/{repo}/readme`, `GET /rate_limit`.
- **Authentication**: Optional `GITHUB_TOKEN` via `Authorization: Bearer` header in backend only; unauthenticated fallback supported.
- **Rate-Limit Management**: Monitors `X-RateLimit-Remaining`, `X-RateLimit-Reset`, and `Retry-After`; retries `429`/`403`/`5xx` with bounded exponential backoff + jitter (max 3 retries).
- **Limitations**: Respects GitHub's 100 results/page and 1,000 retrievable results/query ceiling.

## D. Search Engine Report
- Expands natural-language queries into up to 6 targeted queries (`in:name,description`, `in:readme`, domain synonyms, language/star qualifiers).
- Deduplicates by immutable GitHub `id` while preserving all `matched_queries`.
- Tracks `incomplete_results`, `hit_result_ceiling`, `pages_retrieved`, `duplicates_removed`, `failed_requests`, and `rate_limit_delays` in a transparent Search Coverage Report.

## E. Ranking Engine Report
- **Best Match**: Weighted sum of search relevance (40%), technology/platform match (20%), maintenance activity via `pushed_at` (15%), documentation quality (10%), licence clarity (10%), and adoption signals (5%). Missing data receives `0`.
- **Most Starred**: Descending `stars_count`.
- **Recently Active**: Descending `github_pushed_at` (code push activity, not metadata `updated_at`).

## F. Trending Engine Report
- Persists `RepositorySnapshot` records on discovery and via the periodic background worker.
- Computes `current_stars - previous_stars` and growth percentage (handling `previous_stars == 0` safely) only when snapshots cover the requested 24h/7d/30d interval.
- Displays tracked repository and snapshot counts transparently.

## G. Testing and Verification Report

| Test | Status | Actual result | Evidence |
|---|---|---|---|
| Backend unit & integration suite (`pytest -v`) | PASSED | 11 passed, 0 failed (10 mocked + 1 live GitHub API test) | `backend/tests/test_github_client.py`, `test_search_and_ranking.py`, `test_trending_and_api.py`, `test_live_github.py` |
| Frontend unit suite (`npx vitest run`) | PASSED | 4 passed, 0 failed | `frontend/src/test/App.test.tsx` |
| Frontend TypeScript & Vite build (`npm run build`) | PASSED | 0 errors, built in 3.43s | `tsc -b && vite build` |
| Browser E2E & Screenshots | BLOCKED | Chrome DevTools remote debugging not active (`DevToolsActivePort` not found) | Browser subagent error report |

## H. Runtime Instructions (Windows PowerShell)
- **Backend**:
  - `cd backend`
  - `.\.venv\Scripts\Activate.ps1`
  - `pip install -r requirements.txt`
  - `alembic upgrade head`
  - `uvicorn app.main:app --host 127.0.0.1 --port 8000`
- **Frontend**:
  - `cd frontend`
  - `npm install`
  - `npm run dev`
- **Tests**:
  - Backend: `cd backend; .\.venv\Scripts\pytest.exe -v`
  - Frontend: `cd frontend; npx vitest run`

## I. Environment Configuration
- `.env.example` documents `DATABASE_URL`, `GITHUB_TOKEN`, `CORS_ORIGINS`, `GITHUB_REQUEST_TIMEOUT`, `GITHUB_MAX_CONCURRENCY`, `SEARCH_CACHE_TTL_SECONDS`, and `TRENDING_REFRESH_INTERVAL_MINUTES`.
- `.env` is excluded via `.gitignore`.

## J. Limitations and Outstanding Work
- **Browser E2E & Screenshots**: Blocked in this environment because Chrome remote debugging (`chrome://inspect/#remote-debugging`) was not enabled.
- **Trending History**: Newly initialized databases have no 24h/7d/30d historical snapshots until the background worker or repeated searches accumulate snapshots over time.

## K. Final Project Status
- **Backend & Database**: VERIFIED
- **GitHub API & Multi-Query Search**: VERIFIED
- **Ranking & Trending Logic**: VERIFIED
- **Frontend Build & Unit Tests**: VERIFIED
- **Browser E2E & Visual Screenshots**: BLOCKED (Chrome DevTools remote debugging not enabled)

## L. Screenshots and Evidence
Screenshots could not be captured because Chrome remote debugging was unavailable (`DevToolsActivePort` not found). Enable remote debugging in Chrome (`chrome://inspect/#remote-debugging`) and re-run the browser verification against `http://127.0.0.1:5173`.



---

## M. Independent Engineering Audit

| # | Audit Item | Command / Procedure | Expected Result | Actual Result | Status | Evidence |
|---|---|---|---|---|---|---|
| 1 | Frontend & backend start | `Invoke-RestMethod http://127.0.0.1:8000/api/health`; `Invoke-WebRequest http://127.0.0.1:5173` | Both return HTTP 200 / `status: ok` | `{"status":"ok","app":"RepoLens","github_token_configured":false}` and HTTP `200` | PASS | Live server output |
| 2 | Real GitHub API communication | `pytest -v` (`test_live_github_api_connectivity`) | Live `GET /search/repositories?q=fastapi` returns items | `PASSED` | PASS | `backend/tests/test_live_github.py` |
| 3 | Multiple GitHub queries executed | `pytest -v` (`test_query_expansion_deterministic`, `test_orchestrator_deduplication_and_incomplete_handling`) | Expands query into multiple distinct queries and executes them | `PASSED` | PASS | `backend/tests/test_search_and_ranking.py` |
| 4 | Pagination & 1,000-result ceiling | `pytest -v` (`test_github_search_success_and_pagination`, `test_github_max_result_ceiling_rejected`) | Paginates pages 1–2; rejects `page * per_page > 1000` with 422 | `PASSED` | PASS | `backend/tests/test_github_client.py` |
| 5 | Duplicate removal by GitHub ID | `pytest -v` (`test_orchestrator_deduplication_and_incomplete_handling`) | Deduplicates by `github_id` and records `duplicates_removed` | `PASSED` | PASS | `backend/tests/test_search_and_ranking.py` |
| 6 | Rate-limit handling | `pytest -v` (`test_github_rate_limit_retry_then_succeed`) | Retries 429 with backoff and increments `rate_limit_delays_count` | `PASSED` | PASS | `backend/tests/test_github_client.py` |
| 7 | Star-based sorting | `pytest -v` (`test_trending_intervals_and_missing_history`) | `all_time` sorts descending by `stars_count` | `PASSED` | PASS | `backend/tests/test_trending_and_api.py` |
| 8 | Daily/weekly/monthly trending | `pytest -v` (`test_star_growth_and_zero_baseline`, `test_trending_intervals_and_missing_history`) | Computes `current - previous` and growth % safely | `PASSED` | PASS | `backend/tests/test_trending_and_api.py` |
| 9 | Historical snapshot persistence | `pytest -v` (`test_trending_intervals_and_missing_history`) | Persists and queries `RepositorySnapshot` rows | `PASSED` | PASS | `backend/tests/test_trending_and_api.py` |
| 10 | Missing historical data handling | `pytest -v` (`test_trending_intervals_and_missing_history`) | Repos without sufficient interval history are excluded from interval trending | `PASSED` | PASS | `backend/tests/test_trending_and_api.py` |
| 11 | No fake repository statistics | Code inspection + `RepoCard.tsx` / `TrendingPage.tsx` | All metrics originate from GitHub API or SQLite snapshots | Confirmed; unknown values shown as `Unknown` | PASS | `frontend/src/components/RepoCard.tsx` |
| 12 | All major frontend pages in real browser | `browser` subagent at `http://127.0.0.1:5173` | Navigate all 7 pages and capture screenshots | Chrome DevTools `DevToolsActivePort` not found | BLOCKED | Browser subagent error |
| 13 | Browser console & network inspection | `browser` subagent console/network check | 0 console errors, 0 failed requests | Blocked by item 12 | BLOCKED | Browser subagent error |
| 14 | All backend & frontend tests | `pytest -v`; `npx vitest run; npm run build` | All tests pass, 0 build errors | Backend: 11/11 passed; Frontend: 4/4 passed; Build: 0 errors | PASS | Pytest & Vitest output |
| 15 | Secrets & `.env` check | `Test-Path .env`; `Select-String` on `frontend/src` | No `.env` committed; no tokens in frontend | `.env` absent (`False`); no tokens in `frontend/src` | PASS | PowerShell scan output |
