# Design Document: Freelance Agent

## Overview

The Freelance Agent is a Python-based AI agent that accepts a user's CV as a PDF, extracts structured profile data, searches multiple freelance platforms for matching projects, and generates tailored proposals. It is built on LangChain with an OpenAI LLM backend, using `pdfplumber` for PDF parsing, web scraping/search tools for platform coverage, and a FastAPI backend with a minimal Streamlit or CLI frontend.

The agent follows a pipeline architecture:
1. CV ingestion and parsing
2. Skill extraction and profile structuring
3. Multi-platform project search
4. Result ranking and deduplication
5. Proposal generation on demand

---

## Architecture

```mermaid
flowchart TD
    A[User uploads CV PDF] --> B[CV_Parser]
    B --> C[Structured CV Profile]
    C --> D[Project_Searcher]
    D --> E1[Upwork Adapter]
    D --> E2[Freelancer.com Adapter]
    D --> E3[Malt Adapter]
    D --> E4[Additional Platform Adapters]
    E1 & E2 & E3 & E4 --> F[Result Aggregator]
    F --> G[Deduplicator + Ranker]
    G --> H[Structured Project Results]
    H --> I[User selects a project]
    I --> J[Proposal_Generator]
    C --> J
    J --> K[Generated Proposal Text]
```

---

## Components and Interfaces

### CV_Parser

Responsible for reading a PDF file and extracting structured profile data.

- Library: `pdfplumber` for text extraction (handles complex layouts better than pypdf for CVs)
- LLM post-processing: extracted raw text is passed to the LLM to identify and structure sections
- Output: `CVProfile` data model

```python
def parse_cv(pdf_path: str) -> CVProfile
```

### Project_Searcher

Orchestrates search across all registered platform adapters.

- Accepts a `CVProfile` and generates keyword queries from skills
- Calls each adapter concurrently (asyncio)
- Collects, deduplicates, and returns a ranked list of `Project` objects

```python
async def search_projects(profile: CVProfile) -> list[Project]
```

### Platform Adapters

Each adapter implements a common interface:

```python
class PlatformAdapter(ABC):
    async def search(self, keywords: list[str]) -> list[Project]
    def platform_name(self) -> str
```

Platform access strategy:
- **Upwork**: Upwork has a GraphQL API ([developers.upwork.com](https://developers.upwork.com)) for authenticated access. For unauthenticated/public use, web scraping via `httpx` + `BeautifulSoup` is used as fallback.
- **Freelancer.com**: No stable public API for job search; web scraping via `httpx` + `BeautifulSoup` targeting the public search endpoint.
- **Malt**: Web scraping of public mission listings.
- Additional adapters can be registered via a plugin pattern.

### Result Aggregator + Ranker

- Deduplicates by URL and title similarity (fuzzy match using `rapidfuzz`)
- Scores each project by computing keyword overlap between CV skills and project description
- Sorts by relevance score descending (secondary sort: posting date)

### Proposal_Generator

Uses the LLM to generate a tailored proposal.

```python
def generate_proposal(profile: CVProfile, project: Project) -> str
```

- Prompt template combines: CV summary, relevant skills, project title, and project description
- Detects language of job posting and responds in kind (defaults to English)
- Handles short/vague descriptions with a fallback general-purpose prompt

---

## Data Models

```python
@dataclass
class CVProfile:
    raw_text: str
    name: str
    skills: list[str]           # e.g. ["Python", "React", "REST APIs"]
    experience: list[str]       # job titles / summaries
    education: list[str]
    languages: list[str]
    summary: str                # LLM-generated 2-3 sentence summary

@dataclass
class Owner:
    name: str                   # "Not available" if missing
    company: str                # "Not available" if missing
    profile_url: str            # "Not available" if missing
    contact: str                # email or social link, "Not available" if missing

@dataclass
class Project:
    id: str                     # hash of url
    title: str
    description: str
    platform: str               # e.g. "Upwork"
    url: str
    posted_date: str            # ISO date string or "Not available"
    budget: str                 # e.g. "$500-$1000" or "Not available"
    owner: Owner
    relevance_score: float      # 0.0 - 1.0
```

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Extracted skills are grounded in CV text

*For any* valid CV PDF, every skill extracted by the CV_Parser should be a token or phrase that appears in the raw text extracted from that PDF — the parser should not hallucinate skills absent from the document.

**Validates: Requirements 1.1, 1.2, 1.5**

---

### Property 2: Invalid or unreadable files are always rejected

*For any* input that is not a valid, readable, unencrypted PDF, the CV_Parser should raise an error and never return a CVProfile object.

**Validates: Requirements 1.3, 1.4**

---

### Property 3: Deduplication — no duplicate URLs in results

*For any* set of raw project results collected from multiple platform adapters (including intentional duplicates), the aggregated output list should contain no two projects sharing the same URL.

**Validates: Requirements 2.3**

---

### Property 4: Platform failure isolation

*For any* search run where one or more platform adapters raise an exception, the remaining adapters should still return their results and the failed platform names should appear in the error report.

**Validates: Requirements 2.4**

---

### Property 5: All required project fields are present

*For any* project returned by the Agent, the project object should contain non-null values for: title, description, platform, url, posted_date, budget, owner.name, owner.company, and owner.profile_url (using "Not available" as the sentinel for missing optional data).

**Validates: Requirements 3.1, 3.2, 6.3**

---

### Property 6: Relevance score is always in bounds

*For any* project returned by the ranker, the `relevance_score` field should be a float value in the closed interval [0.0, 1.0].

**Validates: Requirements 3.4**

---

### Property 7: Missing optional fields use sentinel value

*For any* project result where an optional field (budget, contact, posted_date, owner.company) is unavailable, that field should equal the string "Not available" and never be null, None, or an empty string.

**Validates: Requirements 6.4**

---

### Property 8: Proposal is always non-empty

*For any* CVProfile and Project pair (including projects with very short descriptions), the Proposal_Generator should return a non-empty string.

**Validates: Requirements 4.1, 4.5, 4.6**

---

### Property 9: Proposal references project and CV content

*For any* CVProfile with at least one skill that overlaps with the project description, the generated proposal should contain at least one skill from the CVProfile and at least one keyword from the project description.

**Validates: Requirements 4.2, 4.3**

---

### Property 10: Every result is labeled with a known platform

*For any* project in the results list, the `platform` field should be non-empty and match the name of one of the registered platform adapters.

**Validates: Requirements 5.5**

---

### Property 11: Relevance sort is monotonically non-increasing

*For any* list of projects sorted by relevance, each project's `relevance_score` should be greater than or equal to the score of the next project in the list.

**Validates: Requirements 6.1**

---

### Property 12: Per-platform count matches actual results

*For any* result set, the per-platform summary count for each platform should equal the number of projects in the result list with that platform label.

**Validates: Requirements 6.2**

---

## Error Handling

| Scenario | Behavior |
|---|---|
| Non-PDF file uploaded | CV_Parser raises `InvalidFileError` with message |
| Password-protected PDF | CV_Parser raises `UnreadablePDFError` with message |
| Platform adapter HTTP error | Adapter catches exception, logs it, returns empty list + error flag |
| All platforms fail | Agent returns empty results list with per-platform error messages |
| No projects found | Agent returns empty list with suggestion to broaden search |
| Project description too short | Proposal_Generator uses fallback general prompt |
| LLM API unavailable | Raises `LLMUnavailableError` with message |

---

## Testing Strategy

### Dual Testing Approach

Both unit tests and property-based tests are used — they are complementary:
- Unit tests verify specific examples, edge cases, and error conditions
- Property-based tests verify universal properties hold across many generated inputs

### Property-Based Testing

Library: **Hypothesis** (Python)

Each property-based test runs a minimum of 100 iterations. Tests are annotated with the property they validate:

```python
# Feature: freelance-agent, Property 4: Deduplication — no duplicate URLs
@given(st.lists(project_strategy(), min_size=2))
def test_no_duplicate_urls(projects):
    ...
```

### Unit Tests

Framework: **pytest**

Unit tests cover:
- CV_Parser with a known sample PDF → verify expected skills extracted
- CV_Parser with a non-PDF file → verify `InvalidFileError` raised
- Proposal_Generator with a short description → verify fallback prompt used
- Result Aggregator with known duplicate URLs → verify deduplication
- Ranker with known skill overlap → verify ordering

### Test File Structure

```
tests/
  unit/
    test_cv_parser.py
    test_proposal_generator.py
    test_aggregator.py
    test_ranker.py
  property/
    test_cv_parser_props.py
    test_aggregator_props.py
    test_ranker_props.py
    test_proposal_props.py
  fixtures/
    sample_cv.pdf
    sample_projects.json
```
