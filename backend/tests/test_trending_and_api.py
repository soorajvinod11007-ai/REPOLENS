from datetime import datetime, timedelta, timezone

from app.models.repository import Repository, RepositorySnapshot
from app.trending.service import compute_star_growth, get_trending_repositories


def test_star_growth_and_zero_baseline():
    growth, pct = compute_star_growth(150, 100)
    assert growth == 50
    assert pct == 50.0

    growth_zero, pct_zero = compute_star_growth(25, 0)
    assert growth_zero == 25
    assert pct_zero is None


def test_trending_intervals_and_missing_history(db_session):
    now = datetime.now(timezone.utc)
    r1 = Repository(
        github_id=101,
        full_name="org/fast-grower",
        owner="org",
        name="fast-grower",
        html_url="https://github.com/org/fast-grower",
        stars_count=200,
        forks_count=20,
        language="Python",
    )
    r2 = Repository(
        github_id=102,
        full_name="org/no-history",
        owner="org",
        name="no-history",
        html_url="https://github.com/org/no-history",
        stars_count=500,
        forks_count=50,
        language="Python",
    )
    db_session.add_all([r1, r2])
    db_session.flush()

    # r1 has a snapshot from 2 days ago (covers daily)
    db_session.add(
        RepositorySnapshot(
            repository_id=r1.id,
            observed_at=now - timedelta(days=2),
            stars_count=120,
            forks_count=10,
        )
    )
    # r2 only has a snapshot from 1 hour ago (insufficient for daily)
    db_session.add(
        RepositorySnapshot(
            repository_id=r2.id,
            observed_at=now - timedelta(hours=1),
            stars_count=490,
            forks_count=50,
        )
    )
    db_session.commit()

    daily = get_trending_repositories(db_session, period="daily")
    assert len(daily) == 1
    assert daily[0]["repository"].full_name == "org/fast-grower"
    assert daily[0]["star_growth"] == 80

    all_time = get_trending_repositories(db_session, period="all_time")
    assert len(all_time) == 2
    assert all_time[0]["repository"].full_name == "org/no-history"


def test_health_and_compare_endpoints(client, db_session):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

    r1 = Repository(
        github_id=201,
        full_name="a/one",
        owner="a",
        name="one",
        html_url="https://github.com/a/one",
        stars_count=100,
        forks_count=10,
        language="Python",
    )
    r2 = Repository(
        github_id=202,
        full_name="b/two",
        owner="b",
        name="two",
        html_url="https://github.com/b/two",
        stars_count=200,
        forks_count=20,
        language="TypeScript",
    )
    db_session.add_all([r1, r2])
    db_session.commit()

    cmp_resp = client.get("/api/compare?repos=a/one,b/two")
    assert cmp_resp.status_code == 200
    items = cmp_resp.json()["items"]
    assert len(items) == 2
    assert items[0]["repository"]["full_name"] == "a/one"

