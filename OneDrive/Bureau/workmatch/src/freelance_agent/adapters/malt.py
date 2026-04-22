"""RemoteOK adapter (replaces Malt which blocks scraping).

RemoteOK provides a free public JSON API with no authentication required.
Returns remote freelance/contract jobs tagged with relevant technologies.
Requirements: 5.3, 3.1, 3.2, 6.4
"""

import hashlib
import logging
from urllib.parse import quote_plus

import httpx

from freelance_agent.models import NOT_AVAILABLE, Owner, Project
from freelance_agent.adapters.base import PlatformAdapter

logger = logging.getLogger(__name__)

_PLATFORM = "RemoteOK"
# RemoteOK API: filter by tag (first keyword used as primary tag)
_API_URL = "https://remoteok.com/api?tag={tag}"
_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json",
}


class MaltAdapter(PlatformAdapter):
    """Fetches remote jobs from RemoteOK's free public API."""

    def platform_name(self) -> str:
        return _PLATFORM

    async def search(self, keywords: list[str]) -> list[Project]:
        # Use the first keyword as the primary tag filter
        tag = quote_plus(keywords[0].lower()) if keywords else "developer"
        url = _API_URL.format(tag=tag)

        try:
            async with httpx.AsyncClient(headers=_HEADERS, follow_redirects=True, timeout=15) as client:
                response = await client.get(url)
                response.raise_for_status()
        except Exception as exc:
            logger.warning("RemoteOK request failed: %s", exc)
            raise

        return _parse_response(response.json(), keywords)


def _parse_response(data: list, keywords: list[str]) -> list[Project]:
    projects: list[Project] = []

    # First element is metadata, skip it
    items = [item for item in data if isinstance(item, dict) and item.get("id")]

    for item in items[:20]:  # cap at 20 results
        title = item.get("position") or NOT_AVAILABLE
        url = item.get("url") or NOT_AVAILABLE
        description = item.get("description") or NOT_AVAILABLE

        # Strip HTML
        import re
        if description != NOT_AVAILABLE:
            description = re.sub(r"<[^>]+>", " ", description).strip() or NOT_AVAILABLE

        # Salary / budget
        salary_min = item.get("salary_min")
        salary_max = item.get("salary_max")
        if salary_min and salary_max:
            budget_str = f"${salary_min:,}–${salary_max:,}/yr"
        elif salary_min:
            budget_str = f"${salary_min:,}+/yr"
        else:
            budget_str = NOT_AVAILABLE

        # Date
        epoch = item.get("epoch")
        if epoch:
            from datetime import datetime, timezone
            try:
                posted_date = datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%Y-%m-%d")
            except Exception:
                posted_date = NOT_AVAILABLE
        else:
            posted_date = NOT_AVAILABLE

        company = item.get("company") or NOT_AVAILABLE
        company_url = item.get("company_url") or NOT_AVAILABLE
        # RemoteOK sometimes includes apply_url which may be the company site
        apply_url = item.get("apply_url") or NOT_AVAILABLE

        project_id = hashlib.md5(url.encode()).hexdigest()

        projects.append(Project(
            id=project_id,
            title=title,
            description=description,
            platform=_PLATFORM,
            url=url,
            posted_date=posted_date,
            budget=budget_str,
            owner=Owner(
                company=company,
                profile_url=company_url,
                website=company_url if company_url != NOT_AVAILABLE else NOT_AVAILABLE,
            ),
        ))

    return projects
