# Implementation Plan: Freelance Agent

## Overview

Incremental implementation starting from data models and CV parsing, through platform adapters and search orchestration, to proposal generation and the API layer. Each step builds on the previous and is validated before moving forward.

## Tasks

- [x] 1. Set up project structure, dependencies, and data models
  - Create `pyproject.toml` with dependencies: `pdfplumber`, `langchain`, `openai`, `httpx`, `beautifulsoup4`, `rapidfuzz`, `fastapi`, `uvicorn`, `hypothesis`, `pytest`, `pytest-asyncio`
  - Create directory structure: `src/freelance_agent/`, `tests/unit/`, `tests/property/`, `tests/fixtures/`
  - Implement `models.py` with `CVProfile`, `Owner`, `Project` dataclasses
  - _Requirements: 3.1, 3.2, 3.4_

- [x] 1.1 Write unit tests for data model field defaults

  - Verify sentinel "Not available" defaults on Owner and Project optional fields
  - _Requirements: 6.4_

- [x] 2. Implement CV_Parser
  - [x] 2.1 Implement `cv_parser.py` with `parse_cv(pdf_path: str) -> CVProfile`
    - Use `pdfplumber` to extract raw text from PDF
    - Pass raw text to LLM via LangChain to extract structured sections (skills, experience, education, languages, summary)
    - Raise `InvalidFileError` for non-PDF inputs and `UnreadablePDFError` for password-protected/corrupt files
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_

  - [x] 2.2 Write unit tests for CV_Parser

    - Test with `tests/fixtures/sample_cv.pdf` → verify expected skills present
    - Test with a `.txt` file → verify `InvalidFileError` raised
    - Test with a password-protected PDF fixture → verify `UnreadablePDFError` raised
    - _Requirements: 1.1, 1.3, 1.4_

  - [ ]* 2.3 Write property test for CV_Parser skill grounding (Property 1)
    - **Property 1: Extracted skills are grounded in CV text**
    - **Validates: Requirements 1.1, 1.2, 1.5**

  - [ ]* 2.4 Write property test for invalid file rejection (Property 2)
    - **Property 2: Invalid or unreadable files are always rejected**
    - **Validates: Requirements 1.3, 1.4**

- [x] 3. Checkpoint — Ensure all CV parser tests pass, ask the user if questions arise.

- [x] 4. Implement Platform Adapters
  - [x] 4.1 Implement `adapters/base.py` with abstract `PlatformAdapter` class
    - Define `async def search(self, keywords: list[str]) -> list[Project]` interface
    - Define `def platform_name(self) -> str` interface
    - _Requirements: 5.4_

  - [x] 4.2 Implement `adapters/upwork.py` — Upwork adapter
    - Scrape Upwork public search results using `httpx` + `BeautifulSoup`
    - Map scraped data to `Project` and `Owner` models, using "Not available" for missing fields
    - _Requirements: 5.1, 3.1, 3.2, 6.4_

  - [x] 4.3 Implement `adapters/freelancer.py` — Freelancer.com adapter
    - Scrape Freelancer.com public search results using `httpx` + `BeautifulSoup`
    - Map scraped data to `Project` and `Owner` models
    - _Requirements: 5.2, 3.1, 3.2, 6.4_

  - [x] 4.4 Implement `adapters/malt.py` — Malt adapter
    - Scrape Malt public mission listings using `httpx` + `BeautifulSoup`
    - Map scraped data to `Project` and `Owner` models
    - _Requirements: 5.3, 3.1, 3.2, 6.4_

  - [ ]* 4.5 Write unit tests for each adapter
    - Mock HTTP responses with known HTML fixtures
    - Verify correct field mapping and "Not available" sentinel usage
    - _Requirements: 5.1, 5.2, 5.3, 6.4_

  - [ ]* 4.6 Write property test for platform labeling (Property 10)
    - **Property 10: Every result is labeled with a known platform**
    - **Validates: Requirements 5.5**

  - [ ]* 4.7 Write property test for missing fields sentinel (Property 7)
    - **Property 7: Missing optional fields use sentinel value**
    - **Validates: Requirements 6.4**

- [x] 5. Implement Result Aggregator and Ranker
  - [x] 5.1 Implement `aggregator.py` with deduplication and relevance ranking
    - Deduplicate by URL (exact match) and title similarity (`rapidfuzz` threshold ≥ 0.9)
    - Compute `relevance_score` as keyword overlap ratio between CV skills and project description
    - Clamp score to [0.0, 1.0]
    - Sort results by `relevance_score` descending, then by `posted_date` descending
    - _Requirements: 2.3, 3.4, 6.1_

  - [ ]* 5.2 Write unit tests for aggregator
    - Test deduplication with known duplicate URLs
    - Test ranking order with known skill overlaps
    - _Requirements: 2.3, 3.4_

  - [ ]* 5.3 Write property test for deduplication (Property 3)
    - **Property 3: Deduplication — no duplicate URLs in results**
    - **Validates: Requirements 2.3**

  - [ ]* 5.4 Write property test for relevance score bounds (Property 6)
    - **Property 6: Relevance score is always in bounds**
    - **Validates: Requirements 3.4**

  - [ ]* 5.5 Write property test for relevance sort order (Property 11)
    - **Property 11: Relevance sort is monotonically non-increasing**
    - **Validates: Requirements 6.1**

- [x] 6. Implement Project_Searcher
  - [x] 6.1 Implement `project_searcher.py` with `async search_projects(profile: CVProfile) -> tuple[list[Project], dict[str, str]]`
    - Register Upwork, Freelancer, and Malt adapters
    - Run all adapters concurrently with `asyncio.gather`
    - Catch per-adapter exceptions, collect failed platform names
    - Pass results to aggregator
    - Return (projects, errors_by_platform)
    - _Requirements: 2.1, 2.2, 2.4, 5.4_

  - [ ]* 6.2 Write unit tests for Project_Searcher
    - Test that at least 3 adapters are called
    - Test that search queries include CV skills
    - _Requirements: 2.1, 2.2_

  - [ ]* 6.3 Write property test for platform failure isolation (Property 4)
    - **Property 4: Platform failure isolation**
    - **Validates: Requirements 2.4**

- [x] 7. Checkpoint — Ensure all search and aggregation tests pass, ask the user if questions arise.

- [x] 8. Implement Proposal_Generator
  - [x] 8.1 Implement `proposal_generator.py` with `generate_proposal(profile: CVProfile, project: Project) -> str`
    - Build LangChain prompt template combining CV summary, skills, project title, and description
    - Use fallback general prompt when project description is shorter than 50 characters
    - Return generated proposal as plain string
    - _Requirements: 4.1, 4.2, 4.3, 4.5, 4.6_

  - [ ]* 8.2 Write unit tests for Proposal_Generator
    - Test with a short description → verify non-empty output and fallback path triggered
    - Test with a full description → verify output contains at least one CV skill
    - _Requirements: 4.1, 4.6_

  - [ ]* 8.3 Write property test for proposal non-emptiness (Property 8)
    - **Property 8: Proposal is always non-empty**
    - **Validates: Requirements 4.1, 4.5, 4.6**

  - [ ]* 8.4 Write property test for proposal content relevance (Property 9)
    - **Property 9: Proposal references project and CV content**
    - **Validates: Requirements 4.2, 4.3**

- [x] 9. Implement per-platform result summary
  - Add `summarize_by_platform(projects: list[Project]) -> dict[str, int]` to `aggregator.py`
  - _Requirements: 6.2_

  - [ ]* 9.1 Write property test for per-platform count accuracy (Property 12)
    - **Property 12: Per-platform count matches actual results**
    - **Validates: Requirements 6.2**

- [x] 10. Implement required fields validation (Property 5)
  - Add `validate_project(project: Project) -> bool` to `models.py` that checks all required fields are non-null and non-empty
  - _Requirements: 3.1, 3.2_

  - [ ]* 10.1 Write property test for required fields presence (Property 5)
    - **Property 5: All required project fields are present**
    - **Validates: Requirements 3.1, 3.2, 6.3**

- [x] 11. Implement FastAPI backend
  - [x] 11.1 Implement `api.py` with FastAPI app and these endpoints:
    - `POST /cv/upload` — accepts PDF file, returns parsed CVProfile JSON
    - `POST /projects/search` — accepts CVProfile JSON, returns projects list + per-platform summary + errors
    - `POST /proposals/generate` — accepts CVProfile + Project JSON, returns proposal string
    - _Requirements: 1.1, 2.1, 4.1, 6.2_

  - [ ]* 11.2 Write unit tests for API endpoints
    - Test each endpoint with valid and invalid inputs
    - Verify error responses for invalid PDF upload
    - _Requirements: 1.3, 3.1, 4.1_

- [x] 12. Final checkpoint — Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster MVP
- Each task references specific requirements for traceability
- Property tests use Hypothesis with minimum 100 iterations per test
- Unit tests use pytest with fixture files in `tests/fixtures/`
