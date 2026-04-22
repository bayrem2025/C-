"""Jobicy adapter — free public remote jobs API, no authentication required.

Used as the Freelancer.com substitute since their API blocks unauthenticated access.
Requirements: 5.2, 3.1, 3.2, 6.4
"""

import hashlib
import logging
import re
from urllib.parse import quote_plus

import httpx

from freelance_agent.models import NOT_AVAILABLE, Owner, Project
from freelance_agent.adapters.base import PlatformAdapter

logger = logging.getLogger(__name__)

_PLATFORM = "Jobicy"
_API_URL = "https://jobicy.com/api/v2/remote-jobs?count=20&tag={tag}"
_HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}


class FreelancerAdapter(PlatformAdapter):
    """Fetches remote jobs from Jobicy's free public API."""

    def platform_name(self) -> str:
        return _PLATFORM

    async def search(self, keywords: list[str]) -> list[Project]:
        tag = quote_plus(keywords[0].lower()) if keywords else "developer"
        url = _API_URL.format(tag=tag)

        try:
            async with httpx.AsyncClient(headers=_HEADERS, follow_redirects=True, timeout=15) as client:
                response = await client.get(url)
                response.raise_for_status()
        except Exception as exc:
            logger.warning("Jobicy request failed: %s", exc)
            raise

        return _parse_response(response.json())


def _parse_response(data: dict) -> list[Project]:
    projects: list[Project] = []

    for item in data.get("jobs", []):
        title = item.get("jobTitle") or NOT_AVAILABLE
        url = item.get("url") or NOT_AVAILABLE
        description = re.sub(r"<[^>]+>", " ", item.get("jobDescription") or "").strip() or NOT_AVAILABLE
        company = item.get("companyName") or NOT_AVAILABLE
        posted_date = (item.get("pubDate") or "")[:10] or NOT_AVAILABLE

        salary_min = item.get("annualSalaryMin")
        salary_max = item.get("annualSalaryMax")
        if salary_min and salary_max:
            budget_str = f"${salary_min:,}–${salary_max:,}/yr"
        else:
            budget_str = NOT_AVAILABLE

        project_id = hashlib.md5(url.encode()).hexdigest()
        projects.append(Project(
            id=project_id,
            title=title,
            description=description[:800],
            platform=_PLATFORM,
            url=url,
            posted_date=posted_date,
            budget=budget_str,
            owner=Owner(company=company),
        ))

    return projects
