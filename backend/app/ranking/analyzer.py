from datetime import datetime, timezone
from typing import Any


def _parse_dt(value: str | datetime | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def compute_health_indicators(repo: dict[str, Any], readme_text: str | None = None) -> list[str]:
    indicators: list[str] = []
    if repo.get("is_archived") or repo.get("archived"):
        indicators.append("archived")
    if repo.get("is_fork") or repo.get("fork"):
        indicators.append("forked_repository")

    license_name = repo.get("license_name") or (repo.get("license") or {}).get("spdx_id")
    if not license_name or license_name == "NOASSERTION":
        indicators.append("no_detectable_license")

    pushed_at = _parse_dt(repo.get("github_pushed_at") or repo.get("pushed_at"))
    if pushed_at:
        days_since_push = (datetime.now(timezone.utc) - pushed_at).days
        if days_since_push > 365:
            indicators.append("outdated_activity")

    stars = repo.get("stars_count", repo.get("stargazers_count", 0)) or 0
    if stars < 10:
        indicators.append("low_adoption")

    if readme_text is not None:
        if len(readme_text.strip()) < 100:
            indicators.append("missing_or_minimal_documentation")
        elif len(readme_text.strip()) >= 500:
            indicators.append("good_documentation")
    elif repo.get("has_readme") is False:
        indicators.append("missing_or_minimal_documentation")

    return indicators


def score_repository(
    repo: dict[str, Any],
    keywords: list[str],
    matched_queries_count: int,
    total_queries_count: int,
    preferred_language: str | None = None,
    readme_text: str | None = None,
) -> tuple[float, dict[str, float], str]:
    """
    Score a repository using Best Match weights:
    - Search relevance: 40%
    - Technology & platform match: 20%
    - Maintenance activity: 15%
    - Documentation quality: 10%
    - Licence clarity: 10%
    - Adoption signals: 5%
    Missing data never receives a positive score.
    """
    name = (repo.get("full_name") or "").lower()
    desc = (repo.get("description") or "").lower()
    topics = [t.lower() for t in (repo.get("topics") or [])]
    lang = (repo.get("language") or "").lower()

    # 1. Search relevance (0..40)
    query_ratio = min(1.0, matched_queries_count / max(1, total_queries_count))
    kw_hits = 0
    for kw in keywords:
        if kw in name or kw in desc or any(kw in t for t in topics):
            kw_hits += 1
    kw_ratio = min(1.0, kw_hits / max(1, len(keywords))) if keywords else 0.0
    search_relevance = round(40.0 * (0.5 * query_ratio + 0.5 * kw_ratio), 2)

    # 2. Technology & platform match (0..20)
    tech_score = 0.0
    if preferred_language and lang and preferred_language.lower() == lang:
        tech_score += 12.0
    elif lang and any(kw == lang for kw in keywords):
        tech_score += 12.0
    topic_hits = sum(1 for kw in keywords if any(kw in t for t in topics))
    if topic_hits > 0:
        tech_score += min(8.0, topic_hits * 4.0)
    tech_score = round(min(20.0, tech_score), 2)

    # 3. Maintenance activity (0..15) - based on pushed_at (code activity)
    maintenance = 0.0
    pushed_at = _parse_dt(repo.get("github_pushed_at") or repo.get("pushed_at"))
    is_archived = bool(repo.get("is_archived") or repo.get("archived"))
    if pushed_at and not is_archived:
        days = (datetime.now(timezone.utc) - pushed_at).days
        if days <= 30:
            maintenance = 15.0
        elif days <= 90:
            maintenance = 12.0
        elif days <= 180:
            maintenance = 9.0
        elif days <= 365:
            maintenance = 5.0
        else:
            maintenance = 1.0

    # 4. Documentation quality (0..10)
    doc_score = 0.0
    if readme_text:
        if len(readme_text) >= 1000:
            doc_score += 6.0
        elif len(readme_text) >= 200:
            doc_score += 4.0
    if desc and len(desc) >= 20:
        doc_score += 2.0
    if repo.get("homepage_url") or repo.get("homepage"):
        doc_score += 2.0
    doc_score = round(min(10.0, doc_score), 2)

    # 5. Licence clarity (0..10)
    license_name = repo.get("license_name") or (repo.get("license") or {}).get("spdx_id")
    licence_score = 10.0 if (license_name and license_name != "NOASSERTION") else 0.0

    # 6. Adoption signals (0..5)
    stars = repo.get("stars_count", repo.get("stargazers_count", 0)) or 0
    if stars >= 1000:
        adoption = 5.0
    elif stars >= 200:
        adoption = 4.0
    elif stars >= 50:
        adoption = 3.0
    elif stars >= 10:
        adoption = 2.0
    elif stars >= 1:
        adoption = 1.0
    else:
        adoption = 0.0

    total = round(search_relevance + tech_score + maintenance + doc_score + licence_score + adoption, 2)
    breakdown = {
        "search_relevance": search_relevance,
        "technology_match": tech_score,
        "maintenance_activity": maintenance,
        "documentation_quality": doc_score,
        "licence_clarity": licence_score,
        "adoption_signals": adoption,
    }

    reasons: list[str] = []
    if kw_hits > 0:
        reasons.append(f"matches {kw_hits}/{max(1, len(keywords))} project keywords")
    if matched_queries_count > 1:
        reasons.append(f"discovered by {matched_queries_count} expanded queries")
    if tech_score >= 12.0 and lang:
        reasons.append(f"uses {lang}")
    if maintenance >= 12.0:
        reasons.append("actively maintained")
    if licence_score > 0:
        reasons.append(f"clear licence ({license_name})")
    if is_archived:
        reasons.append("archived repository")

    explanation = "Recommended because it " + ", ".join(reasons) + "." if reasons else "Matched search criteria."
    return total, breakdown, explanation

