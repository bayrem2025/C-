"""Outreach Generator — produces cold email, LinkedIn message, and WhatsApp message.

Helps freelancers contact job posters directly without needing a platform subscription.
"""

import os
from dataclasses import dataclass

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

from freelance_agent.models import CVProfile, Project


@dataclass
class OutreachKit:
    """All outreach messages for a single job opportunity."""
    cold_email_subject: str
    cold_email_body: str
    linkedin_message: str
    whatsapp_message: str


_EMAIL_PROMPT = ChatPromptTemplate.from_messages([
    ("system", (
        "You are an expert at writing cold outreach emails for freelancers. "
        "Write a short, professional cold email (max 150 words) from the freelancer to the company. "
        "The email should: introduce the freelancer briefly, mention 2-3 relevant skills, "
        "reference the specific job title, and end with a clear call to action. "
        "Also provide a compelling subject line. "
        "Format your response as:\nSUBJECT: <subject line>\n\n<email body>"
    )),
    ("human", (
        "Freelancer name: {name}\n"
        "Freelancer summary: {summary}\n"
        "Top skills: {skills}\n\n"
        "Company: {company}\n"
        "Job title: {title}\n"
        "Job description (excerpt): {description}\n\n"
        "Write the cold email:"
    )),
])

_LINKEDIN_PROMPT = ChatPromptTemplate.from_messages([
    ("system", (
        "You are an expert at writing LinkedIn connection request messages for freelancers. "
        "Write a short LinkedIn message (max 300 characters — LinkedIn's connection limit). "
        "Be friendly, mention the job title, and highlight one key skill. No fluff."
    )),
    ("human", (
        "Freelancer name: {name}\n"
        "Top skills: {skills}\n"
        "Company: {company}\n"
        "Job title: {title}\n\n"
        "Write the LinkedIn connection message:"
    )),
])

_WHATSAPP_PROMPT = ChatPromptTemplate.from_messages([
    ("system", (
        "You are an expert at writing short WhatsApp messages for freelancers reaching out to potential clients. "
        "Write a casual but professional WhatsApp message (max 200 words). "
        "It should feel human, not like a template. Mention the job, 1-2 skills, and ask if they're still hiring."
    )),
    ("human", (
        "Freelancer name: {name}\n"
        "Summary: {summary}\n"
        "Top skills: {skills}\n"
        "Company: {company}\n"
        "Job title: {title}\n\n"
        "Write the WhatsApp message:"
    )),
])


def generate_outreach(profile: CVProfile, project: Project) -> OutreachKit:
    """Generate a full outreach kit for a job opportunity.

    Args:
        profile: The freelancer's parsed CV profile.
        project: The target job/project.

    Returns:
        OutreachKit with cold email, LinkedIn message, and WhatsApp message.
    """
    llm = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=0.7,
        openai_api_base=os.getenv("OPENAI_BASE_URL"),
    )

    skills_str = ", ".join(profile.skills[:6])
    company = project.owner.company if project.owner.company != "Not available" else "the company"
    desc_excerpt = project.description[:300] if project.description != "Not available" else project.title

    common = {
        "name": profile.name,
        "summary": profile.summary,
        "skills": skills_str,
        "company": company,
        "title": project.title,
        "description": desc_excerpt,
    }

    # Generate all three in sequence (could be parallelised but keeps it simple)
    email_raw = ((_EMAIL_PROMPT | llm).invoke(common)).content.strip()
    linkedin_raw = ((_LINKEDIN_PROMPT | llm).invoke(common)).content.strip()
    whatsapp_raw = ((_WHATSAPP_PROMPT | llm).invoke(common)).content.strip()

    # Parse subject + body from email response
    subject = ""
    body = email_raw
    if email_raw.upper().startswith("SUBJECT:"):
        lines = email_raw.split("\n", 2)
        subject = lines[0].replace("SUBJECT:", "").replace("Subject:", "").strip()
        body = "\n".join(lines[1:]).strip()

    return OutreachKit(
        cold_email_subject=subject or f"Freelance inquiry — {project.title}",
        cold_email_body=body,
        linkedin_message=linkedin_raw,
        whatsapp_message=whatsapp_raw,
    )
