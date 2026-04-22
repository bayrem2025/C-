"""Abstract base class for platform adapters — Requirement 5.4."""

from abc import ABC, abstractmethod

from freelance_agent.models import Project


class PlatformAdapter(ABC):
    """Common interface every platform adapter must implement."""

    @abstractmethod
    async def search(self, keywords: list[str]) -> list[Project]:
        """Search the platform for projects matching *keywords*.

        Args:
            keywords: List of skill/keyword strings derived from the user's CV.

        Returns:
            List of Project objects found on this platform.
        """

    @abstractmethod
    def platform_name(self) -> str:
        """Return the canonical name of this platform (e.g. 'Upwork')."""
