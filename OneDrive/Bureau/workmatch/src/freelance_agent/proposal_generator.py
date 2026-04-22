"""Proposal Generator — Requirements 4.1, 4.2, 4.3, 4.5, 4.6."""

import os

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

from freelance_agent.models import CVProfile, Project

_SHORT_DESC_THRESHOLD = 50  # characters — Requirement 4.6

_FULL_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        (
            "You are an expert freelance proposal writer. "
            "Write a professional, personalized proposal for the job posting below. "
            "Highlight the candidate's relevant skills and experience. "
            "Match the language of the job posting where possible. "
            "Be concise, compelling, and specific."
        ),
    ),
    (
        "human",
        (
            "Candidate summary: {summary}\n"
            "Candidate skills: {skills}\n\n"
            "Job title: {title}\n"
            "Job description: {description}\n\n"
            "Write the proposal:"
        ),
    ),
])

_FALLBACK_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        (
            "You are an expert freelance proposal writer. "
            "Write a professional general-purpose proposal based on the candidate's profile. "
            "The job description is brief, so focus on the candidate's strengths."
        ),
    ),
    (
        "human",
        (
            "Candidate summary: {summary}\n"
            "Candidate skills: {skills}\n\n"
            "Job title: {title}\n\n"
            "Write the proposal:"
        ),
    ),
])


def generate_proposal(profile: CVProfile, project: Project) -> str:
    """Generate a tailored proposal for *project* based on *profile*.

    Uses a fallback general prompt when the project description is shorter
    than 50 characters (Requirement 4.6).

    Args:
        profile: Parsed CV profile of the freelancer.
        project: The target project/job listing.

    Returns:
        Full proposal text as a plain string.
    """
    llm = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=0.7,
        openai_api_base=os.getenv("OPENAI_BASE_URL"),
    )

    skills_str = ", ".join(profile.skills)
    use_fallback = len(project.description.strip()) < _SHORT_DESC_THRESHOLD

    if use_fallback:
        chain = _FALLBACK_PROMPT | llm
        result = chain.invoke({
            "summary": profile.summary,
            "skills": skills_str,
            "title": project.title,
        })
    else:
        chain = _FULL_PROMPT | llm
        result = chain.invoke({
            "summary": profile.summary,
            "skills": skills_str,
            "title": project.title,
            "description": project.description,
        })

    return result.content.strip()
