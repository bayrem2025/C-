"""Arbeitnow adapter — free public job API, no authentication required.

Used as the primary source since Upwork blocks all automated access.
Requirements: 5.1, 3.1, 3.2, 6.4
"""

import hashlib
import logging
import re

import httpx

from freelance_agent.models import NOT_AVAILABLE, Owner, Project
from freelance_agent.adapters.base import PlatformAdapter

logger = logging.getLogger(__name__)

_PLATFORM = "Arbeitnow"
_API_URL = "https://arbeitnow.com/api/job-board-api"
_HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}


class UpworkAdapter(PlatformAdapter):
    """Fetches jobs from Arbeitnow's free public API."""

    def platform_name(self) -> str:
        return _PLATFORM

    async def search(self, keywords: list[str]) -> list[Project]:
        try:
            async with httpx.AsyncClient(headers=_HEADERS, follow_redirects=True, timeout=15) as client:
                response = await client.get(_API_URL)
                response.raise_for_status()
        except Exception as exc:
            logger.warning("Arbeitnow request failed: %s", exc)
            raise

        return _parse_response(response.json(), keywords)


def _parse_response(data: dict, keywords: list[str]) -> list[Project]:
    projects: list[Project] = []
    kw_lower = [k.lower() for k in keywords]

    for item in data.get("data", []):
        title = item.get("title") or NOT_AVAILABLE
        url = item.get("url") or NOT_AVAILABLE
        description = re.sub(r"<[^>]+>", " ", item.get("description") or "").strip() or NOT_AVAILABLE
        company = item.get("company_name") or NOT_AVAILABLE
        posted_date = str(item.get("created_at") or "")[:10] or NOT_AVAILABLE

        # Filter to jobs relevant to the CV keywords
        searchable = (title + " " + description).lower()
        if not any(kw in searchable for kw in kw_lower):
            continue

        project_id = hashlib.md5(url.encode()).hexdigest()
        projects.append(Project(
            id=project_id,
            title=title,
            description=description[:800],
            platform=_PLATFORM,
            url=url,
            posted_date=posted_date,
            budget=NOT_AVAILABLE,
            owner=Owner(company=company),
        ))

        if len(projects) >= 15:
            break

    return projects
