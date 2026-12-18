import pytest

from app.services.github_client import GitHubClient


@pytest.mark.asyncio
async def test_live_github_api_connectivity():
    """Live integration test against public GitHub REST API."""
    client = GitHubClient(cache_ttl=0)
    data = await client.search_repositories("fastapi", per_page=3, page=1)
    assert "items" in data
    assert len(data["items"]) > 0
    assert data["total_count"] > 0

