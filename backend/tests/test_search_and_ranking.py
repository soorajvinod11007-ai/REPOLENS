import httpx
import pytest

from app.models.repository import SearchResult
from app.ranking.analyzer import score_repository
from app.search.orchestrator import SearchOrchestrator
from app.search.query_expander import QueryExpander
from app.services.github_client import GitHubClient


def test_query_expansion_deterministic():
    expander = QueryExpander()
    queries = expander.expand("I want to build a Python Android APK reverse-engineering tool")
    assert len(queries) >= 3
    texts = [q.query_text for q in queries]
    assert any("language:python" in t for t in texts)
    assert len(set(t.lower() for t in texts)) == len(texts)


def test_repository_scoring_and_missing_data():
    rich_repo = {
        "full_name": "skylot/jadx",
        "description": "Dex to Java decompiler for Android APK reverse engineering",
        "language": "Java",
        "topics": ["android", "apk", "decompiler"],
        "stargazers_count": 40000,
        "license": {"spdx_id": "Apache-2.0"},
        "pushed_at": "2026-12-01T00:00:00Z",
        "archived": False,
        "homepage": "https://github.com/skylot/jadx",
    }
    sparse_repo = {
        "full_name": "user/unknown",
        "description": None,
        "language": None,
        "topics": [],
        "stargazers_count": 0,
        "license": None,
        "pushed_at": None,
        "archived": False,
    }
    s_rich, bd_rich, _ = score_repository(rich_repo, ["android", "apk", "decompiler"], 2, 4)
    s_sparse, bd_sparse, _ = score_repository(sparse_repo, ["android", "apk", "decompiler"], 1, 4)

    assert s_rich > s_sparse
    assert bd_sparse["licence_clarity"] == 0.0
    assert bd_sparse["adoption_signals"] == 0.0
    assert bd_sparse["maintenance_activity"] == 0.0


@pytest.mark.asyncio
async def test_orchestrator_deduplication_and_incomplete_handling(db_session):
    def handler(request: httpx.Request) -> httpx.Response:
        q = request.url.params.get("q", "")
        is_incomplete = "in:readme" in q
        return httpx.Response(
            200,
            json={
                "total_count": 1,
                "incomplete_results": is_incomplete,
                "items": [
                    {
                        "id": 999001,
                        "full_name": "androguard/androguard",
                        "name": "androguard",
                        "owner": {"login": "androguard"},
                        "html_url": "https://github.com/androguard/androguard",
                        "description": "Reverse engineering and analysis of Android applications",
                        "language": "Python",
                        "topics": ["android", "apk", "reverse-engineering"],
                        "stargazers_count": 5000,
                        "forks_count": 1000,
                        "open_issues_count": 50,
                        "watchers_count": 5000,
                        "default_branch": "master",
                        "license": {"name": "Apache License 2.0", "spdx_id": "Apache-2.0"},
                        "archived": False,
                        "fork": False,
                        "created_at": "2015-01-01T00:00:00Z",
                        "updated_at": "2026-12-10T00:00:00Z",
                        "pushed_at": "2026-12-10T00:00:00Z",
                    }
                ],
            },
        )

    client = GitHubClient(transport=httpx.MockTransport(handler), cache_ttl=0)
    orchestrator = SearchOrchestrator(github_client=client)
    rec = orchestrator.create_search_record(db_session, "Python Android APK reverse engineering")
    completed = await orchestrator.execute_search(db_session, rec.id, max_pages_per_query=1, per_page=10)

    assert completed.status == "completed"
    assert completed.unique_repos_found == 1
    assert completed.duplicates_removed == completed.results_collected - 1
    assert completed.incomplete_searches >= 1

    rows = db_session.query(SearchResult).filter(SearchResult.search_id == completed.id).all()
    assert len(rows) == 1
    assert len(rows[0].matched_queries) >= 2

