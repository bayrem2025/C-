"""Result Aggregator and Ranker — Requirements 2.3, 3.4, 6.1, 6.2."""

from rapidfuzz import fuzz

from freelance_agent.models import NOT_AVAILABLE, Project

_TITLE_SIMILARITY_THRESHOLD = 90  # rapidfuzz score out of 100


def aggregate(projects: list[Project], cv_skills: list[str]) -> list[Project]:
    """Deduplicate, score, and sort a flat list of projects from all adapters.

    Steps:
    1. Deduplicate by exact URL match.
    2. Deduplicate by title similarity (rapidfuzz ratio ≥ 0.9).
    3. Compute relevance_score for each project.
    4. Sort by relevance_score descending, then posted_date descending.

    Args:
        projects: Raw combined results from all platform adapters.
        cv_skills: List of skills extracted from the user's CV.

    Returns:
        Deduplicated, scored, and sorted list of Project objects.
    """
    deduped = _deduplicate(projects)
    scored = [_score(p, cv_skills) for p in deduped]
    return _sort(scored)


def summarize_by_platform(projects: list[Project]) -> dict[str, int]:
    """Return a count of projects per platform.

    Args:
        projects: List of Project objects.

    Returns:
        Mapping of platform name → project count.
    """
    summary: dict[str, int] = {}
    for project in projects:
        summary[project.platform] = summary.get(project.platform, 0) + 1
    return summary


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _deduplicate(projects: list[Project]) -> list[Project]:
    """Remove duplicates by URL (exact) and title similarity (fuzzy)."""
    seen_urls: set[str] = set()
    seen_titles: list[str] = []
    result: list[Project] = []

    for project in projects:
        # Exact URL deduplication
        if project.url in seen_urls:
            continue
        seen_urls.add(project.url)

        # Fuzzy title deduplication
        title = project.title
        if _is_similar_title(title, seen_titles):
            continue
        seen_titles.append(title)

        result.append(project)

    return result


def _is_similar_title(title: str, seen: list[str]) -> bool:
    """Return True if *title* is too similar to any title already in *seen*."""
    if title == NOT_AVAILABLE:
        return False
    for existing in seen:
        if existing == NOT_AVAILABLE:
            continue
        if fuzz.ratio(title.lower(), existing.lower()) >= _TITLE_SIMILARITY_THRESHOLD:
            return True
    return False


def _score(project: Project, cv_skills: list[str]) -> Project:
    """Compute and attach a relevance_score to *project* (mutates a copy)."""
    if not cv_skills:
        project.relevance_score = 0.0
        return project

    text = (project.title + " " + project.description).lower()
    matches = sum(1 for skill in cv_skills if skill.lower() in text)
    raw_score = matches / len(cv_skills)
    project.relevance_score = max(0.0, min(1.0, raw_score))
    return project


def _sort(projects: list[Project]) -> list[Project]:
    """Sort by relevance_score desc, then posted_date desc (lexicographic)."""
    return sorted(
        projects,
        key=lambda p: (
            -p.relevance_score,
            # ISO date strings sort correctly lexicographically; "Not available" goes last
            "" if p.posted_date == NOT_AVAILABLE else p.posted_date,
        ),
        reverse=False,
    )
