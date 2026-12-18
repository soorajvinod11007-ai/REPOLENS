import json
import httpx
import pytest

from app.services.github_client import GitHubAPIError, GitHubClient


@pytest.mark.asyncio
async def test_github_search_success_and_pagination():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        page = request.url.params.get("page", "1")
        return httpx.Response(
            200,
            json={
                "total_count": 2,
                "incomplete_results": False,
                "items": [
                    {
                        "id": 100 + int(page),
                        "full_name": f"org/repo-{page}",
                        "name": f"repo-{page}",
                        "owner": {"login": "org"},
                        "html_url": f"https://github.com/org/repo-{page}",
                        "stargazers_count": 50,
                        "forks_count": 5,
                    }
                ],
            },
            headers={"x-ratelimit-remaining": "9", "x-ratelimit-limit": "10"},
        )

    transport = httpx.MockTransport(handler)
    client = GitHubClient(transport=transport, cache_ttl=0)
    res1 = await client.search_repositories("android apk", per_page=1, page=1)
    res2 = await client.search_repositories("android apk", per_page=1, page=2)

    assert len(res1["items"]) == 1
    assert len(res2["items"]) == 1
    assert res1["items"][0]["id"] != res2["items"][0]["id"]
    assert client.rate_limit.remaining == 9


@pytest.mark.asyncio
async def test_github_max_result_ceiling_rejected():
    client = GitHubClient(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={})))
    with pytest.raises(GitHubAPIError) as exc:
        await client.search_repositories("android", per_page=100, page=11)
    assert exc.value.status_code == 422


@pytest.mark.asyncio
async def test_github_rate_limit_retry_then_succeed():
    attempts = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(
                429,
                json={"message": "rate limit exceeded"},
                headers={"retry-after": "0", "x-ratelimit-remaining": "0"},
            )
        return httpx.Response(200, json={"total_count": 1, "incomplete_results": False, "items": []})

    client = GitHubClient(transport=httpx.MockTransport(handler), cache_ttl=0)
    data = await client.search_repositories("frida")
    assert attempts == 2
    assert client.rate_limit_delays_count == 1
    assert data["total_count"] == 1


@pytest.mark.asyncio
async def test_github_api_failure_handling():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"message": "Internal Server Error"})

    client = GitHubClient(transport=httpx.MockTransport(handler), cache_ttl=0)
    with pytest.raises(GitHubAPIError) as exc:
        await client.search_repositories("test")
    assert exc.value.status_code == 500
