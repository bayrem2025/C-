"""Project Searcher — orchestrates multi-platform search — Requirements 2.1, 2.2, 2.4, 5.4."""

import asyncio
import logging

from freelance_agent.adapters.base import PlatformAdapter
from freelance_agent.adapters.upwork import UpworkAdapter
from freelance_agent.adapters.freelancer import FreelancerAdapter
from freelance_agent.adapters.malt import MaltAdapter
from freelance_agent.aggregator import aggregate
from freelance_agent.models import CVProfile, Project

logger = logging.getLogger(__name__)

# Default registered adapters (Requirement 5.1, 5.2, 5.3)
_DEFAULT_ADAPTERS: list[PlatformAdapter] = [
    UpworkAdapter(),    # via public RSS feed
    FreelancerAdapter(), # via public REST API
    MaltAdapter(),      # RemoteOK public API (replaces Malt which blocks scraping)
]


async def search_projects(
    profile: CVProfile,
    adapters: list[PlatformAdapter] | None = None,
) -> tuple[list[Project], dict[str, str]]:
    """Search all registered platforms for projects matching *profile*.

    Args:
        profile: Parsed CV profile containing skills used as search keywords.
        adapters: Optional list of adapters to use (defaults to the three built-in ones).

    Returns:
        A tuple of:
        - Deduplicated, ranked list of Project objects.
        - Dict mapping failed platform names to their error messages.
    """
    active_adapters = adapters if adapters is not None else _DEFAULT_ADAPTERS
    keywords = profile.skills  # Requirement 2.2

    tasks = {adapter.platform_name(): adapter.search(keywords) for adapter in active_adapters}

    results: list[Project] = []
    errors: dict[str, str] = {}

    # Run all adapters concurrently; isolate per-adapter failures (Requirement 2.4)
    raw_results = await asyncio.gather(
        *tasks.values(),
        return_exceptions=True,
    )

    for platform_name, outcome in zip(tasks.keys(), raw_results):
        if isinstance(outcome, Exception):
            logger.warning("Platform %r failed: %s", platform_name, outcome)
            errors[platform_name] = str(outcome)
        else:
            results.extend(outcome)

    ranked = aggregate(results, profile.skills)
    return ranked, errors
