"""CV Parser — extracts structured CVProfile from a PDF file.

Uses pdfplumber for text extraction and LangChain + OpenAI for structured
section identification (skills, experience, education, languages, summary).
"""

import os
from pathlib import Path

import pdfplumber
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field

from freelance_agent.models import CVProfile


# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------

class InvalidFileError(ValueError):
    """Raised when the uploaded file is not a valid PDF."""


class UnreadablePDFError(IOError):
    """Raised when the PDF is password-protected, corrupt, or otherwise unreadable."""


# ---------------------------------------------------------------------------
# Pydantic schema used by the LLM output parser
# ---------------------------------------------------------------------------

class _CVSections(BaseModel):
    name: str = Field(description="Full name of the CV owner, or 'Unknown' if not found")
    skills: list[str] = Field(description="List of technical and soft skills extracted from the CV")
    experience: list[str] = Field(description="List of job titles or short experience summaries")
    education: list[str] = Field(description="List of education entries (degree, institution)")
    languages: list[str] = Field(description="List of spoken/written languages")
    summary: str = Field(description="2-3 sentence professional summary of the candidate")


# ---------------------------------------------------------------------------
# Prompt template
# ---------------------------------------------------------------------------

_EXTRACTION_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        (
            "You are an expert CV analyst. Extract structured information from the "
            "raw CV text provided by the user. Return ONLY the JSON object matching "
            "the requested schema — do not add commentary.\n\n"
            "{format_instructions}"
        ),
    ),
    ("human", "CV text:\n\n{cv_text}"),
])


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def parse_cv(pdf_path: str) -> CVProfile:
    """Parse a CV PDF and return a structured CVProfile.

    Args:
        pdf_path: Absolute or relative path to the PDF file.

    Returns:
        A populated CVProfile dataclass.

    Raises:
        InvalidFileError: If the file does not exist or is not a PDF.
        UnreadablePDFError: If the PDF is password-protected or corrupt.
    """
    path = Path(pdf_path)

    # --- Validate file exists and has a .pdf extension ---
    if not path.exists():
        raise InvalidFileError(f"File not found: {pdf_path!r}")

    if path.suffix.lower() != ".pdf":
        raise InvalidFileError(
            f"Expected a PDF file, got {path.suffix!r} for file: {pdf_path!r}"
        )

    # --- Extract raw text with pdfplumber ---
    raw_text = _extract_text(path)

    # --- Use LLM to extract structured sections ---
    sections = _extract_sections_with_llm(raw_text)

    return CVProfile(
        raw_text=raw_text,
        name=sections.name,
        skills=sections.skills,
        experience=sections.experience,
        education=sections.education,
        languages=sections.languages,
        summary=sections.summary,
    )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _extract_text(path: Path) -> str:
    """Extract all text from a PDF using pdfplumber.

    Raises:
        UnreadablePDFError: If the PDF is encrypted or cannot be read.
    """
    try:
        with pdfplumber.open(str(path)) as pdf:
            if pdf.metadata.get("Encrypted"):
                raise UnreadablePDFError(
                    f"PDF is encrypted/password-protected: {path!r}"
                )

            pages_text = []
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    pages_text.append(text)

            if not pages_text:
                raise UnreadablePDFError(
                    f"Could not extract any text from PDF (possibly corrupt or image-only): {path!r}"
                )

            return "\n".join(pages_text)

    except UnreadablePDFError:
        raise
    except Exception as exc:
        # pdfplumber may raise various errors for corrupt/encrypted files
        msg = str(exc).lower()
        if any(kw in msg for kw in ("password", "encrypt", "decrypt", "permission")):
            raise UnreadablePDFError(
                f"PDF is password-protected or encrypted: {path!r}"
            ) from exc
        raise UnreadablePDFError(
            f"Failed to read PDF {path!r}: {exc}"
        ) from exc


def _extract_sections_with_llm(raw_text: str) -> _CVSections:
    """Send raw CV text to the LLM and parse the structured response."""
    parser = PydanticOutputParser(pydantic_object=_CVSections)

    llm = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=0,
        openai_api_base=os.getenv("OPENAI_BASE_URL"),
    )

    chain = _EXTRACTION_PROMPT | llm | parser

    result = chain.invoke({
        "cv_text": raw_text,
        "format_instructions": parser.get_format_instructions(),
    })

    return result
