"""Core data models for the Freelance Agent."""

from dataclasses import dataclass, field

NOT_AVAILABLE = "Not available"


@dataclass
class CVProfile:
    """Structured representation of a parsed CV."""

    raw_text: str
    name: str
    skills: list[str]       # e.g. ["Python", "React", "REST APIs"]
    experience: list[str]   # job titles / summaries
    education: list[str]
    languages: list[str]
    summary: str            # LLM-generated 2-3 sentence summary


@dataclass
class Owner:
    """Client or company that posted a freelance project."""

    name: str = NOT_AVAILABLE
    company: str = NOT_AVAILABLE
    profile_url: str = NOT_AVAILABLE
    contact: str = NOT_AVAILABLE      # email or social link
    linkedin_url: str = NOT_AVAILABLE # LinkedIn company or person page
    website: str = NOT_AVAILABLE      # company website
    twitter: str = NOT_AVAILABLE      # Twitter/X handle or URL


@dataclass
class Project:
    """A freelance job listing found on a platform."""

    id: str                         # hash of url
    title: str
    description: str
    platform: str                   # e.g. "Upwork"
    url: str
    posted_date: str = NOT_AVAILABLE  # ISO date string or "Not available"
    budget: str = NOT_AVAILABLE       # e.g. "$500-$1000" or "Not available"
    owner: Owner = field(default_factory=Owner)
    relevance_score: float = 0.0    # 0.0 - 1.0


def validate_project(project: "Project") -> bool:
    """Return True if all required Project fields are non-null and non-empty.

    Required fields: title, description, platform, url, posted_date, budget,
    owner.name, owner.company, owner.profile_url.
    Optional fields use NOT_AVAILABLE as sentinel — that counts as present.

    Requirements: 3.1, 3.2
    """
    required_strings = [
        project.title,
        project.description,
        project.platform,
        project.url,
        project.posted_date,
        project.budget,
        project.owner.name,
        project.owner.company,
        project.owner.profile_url,
    ]
    return all(
        isinstance(v, str) and len(v) > 0
        for v in required_strings
    )
