"""FastAPI backend for the Freelance Agent — Requirements 1.1, 2.1, 4.1, 6.2."""

import tempfile
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from freelance_agent.cv_parser import InvalidFileError, UnreadablePDFError, parse_cv
from freelance_agent.aggregator import summarize_by_platform
from freelance_agent.models import CVProfile, Owner, Project, NOT_AVAILABLE
from freelance_agent.project_searcher import search_projects
from freelance_agent.proposal_generator import generate_proposal

app = FastAPI(title="Freelance Agent API", version="0.1.0")


# ---------------------------------------------------------------------------
# Pydantic request/response schemas
# ---------------------------------------------------------------------------

class OwnerSchema(BaseModel):
    name: str
    company: str
    profile_url: str
    contact: str
    linkedin_url: str = NOT_AVAILABLE
    website: str = NOT_AVAILABLE
    twitter: str = NOT_AVAILABLE


class ProjectSchema(BaseModel):
    id: str
    title: str
    description: str
    platform: str
    url: str
    posted_date: str
    budget: str
    owner: OwnerSchema
    relevance_score: float


class CVProfileSchema(BaseModel):
    raw_text: str
    name: str
    skills: list[str]
    experience: list[str]
    education: list[str]
    languages: list[str]
    summary: str


class SearchResponse(BaseModel):
    projects: list[ProjectSchema]
    summary: dict[str, int]
    errors: dict[str, str]


class ProposalRequest(BaseModel):
    profile: CVProfileSchema
    project: ProjectSchema


class ProposalResponse(BaseModel):
    proposal: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _cv_profile_from_schema(schema: CVProfileSchema) -> CVProfile:
    return CVProfile(
        raw_text=schema.raw_text,
        name=schema.name,
        skills=schema.skills,
        experience=schema.experience,
        education=schema.education,
        languages=schema.languages,
        summary=schema.summary,
    )


def _project_from_schema(schema: ProjectSchema) -> Project:
    return Project(
        id=schema.id,
        title=schema.title,
        description=schema.description,
        platform=schema.platform,
        url=schema.url,
        posted_date=schema.posted_date,
        budget=schema.budget,
        owner=Owner(
            name=schema.owner.name,
            company=schema.owner.company,
            profile_url=schema.owner.profile_url,
            contact=schema.owner.contact,
            linkedin_url=schema.owner.linkedin_url,
            website=schema.owner.website,
            twitter=schema.owner.twitter,
        ),
        relevance_score=schema.relevance_score,
    )


def _project_to_schema(project: Project) -> ProjectSchema:
    return ProjectSchema(
        id=project.id,
        title=project.title,
        description=project.description,
        platform=project.platform,
        url=project.url,
        posted_date=project.posted_date,
        budget=project.budget,
        owner=OwnerSchema(
            name=project.owner.name,
            company=project.owner.company,
            profile_url=project.owner.profile_url,
            contact=project.owner.contact,
            linkedin_url=project.owner.linkedin_url,
            website=project.owner.website,
            twitter=project.owner.twitter,
        ),
        relevance_score=project.relevance_score,
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.post("/cv/upload", response_model=CVProfileSchema, summary="Upload and parse a CV PDF")
async def upload_cv(file: UploadFile = File(...)):
    """Accept a PDF file upload and return the parsed CVProfile as JSON.

    Requirements: 1.1, 1.3, 1.4
    """
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    contents = await file.read()

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(contents)
        tmp_path = tmp.name

    try:
        profile = parse_cv(tmp_path)
    except InvalidFileError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except UnreadablePDFError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        Path(tmp_path).unlink(missing_ok=True)

    return CVProfileSchema(
        raw_text=profile.raw_text,
        name=profile.name,
        skills=profile.skills,
        experience=profile.experience,
        education=profile.education,
        languages=profile.languages,
        summary=profile.summary,
    )


@app.post("/projects/search", response_model=SearchResponse, summary="Search projects matching a CV profile")
async def search(profile_schema: CVProfileSchema):
    """Accept a CVProfile JSON and return ranked projects + per-platform summary + errors.

    Requirements: 2.1, 6.2
    """
    profile = _cv_profile_from_schema(profile_schema)
    projects, errors = await search_projects(profile)
    summary = summarize_by_platform(projects)

    return SearchResponse(
        projects=[_project_to_schema(p) for p in projects],
        summary=summary,
        errors=errors,
    )


@app.post("/proposals/generate", response_model=ProposalResponse, summary="Generate a tailored proposal")
async def generate(request: ProposalRequest):
    """Accept a CVProfile + Project and return a generated proposal string.

    Requirements: 4.1
    """
    profile = _cv_profile_from_schema(request.profile)
    project = _project_from_schema(request.project)
    proposal = generate_proposal(profile, project)
    return ProposalResponse(proposal=proposal)
