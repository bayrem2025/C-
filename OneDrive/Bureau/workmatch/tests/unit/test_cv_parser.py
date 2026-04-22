"""Unit tests for CV_Parser — Requirements 1.1, 1.3, 1.4."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from freelance_agent.cv_parser import (
    InvalidFileError,
    UnreadablePDFError,
    _extract_text,
    parse_cv,
)
from freelance_agent.models import CVProfile

FIXTURES = Path(__file__).parent.parent / "fixtures"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_mock_profile(skills: list[str]) -> CVProfile:
    return CVProfile(
        raw_text="mock",
        name="John Doe",
        skills=skills,
        experience=["Senior Engineer"],
        education=["BSc CS"],
        languages=["English"],
        summary="A skilled engineer.",
    )


# ---------------------------------------------------------------------------
# Requirement 1.3 — non-PDF file raises InvalidFileError
# ---------------------------------------------------------------------------

class TestInvalidFileError:
    def test_txt_file_raises_invalid_file_error(self):
        """A .txt file must raise InvalidFileError (Requirement 1.3)."""
        txt_path = str(FIXTURES / "not_a_pdf.txt")
        with pytest.raises(InvalidFileError):
            parse_cv(txt_path)

    def test_nonexistent_file_raises_invalid_file_error(self):
        """A path that does not exist must raise InvalidFileError."""
        with pytest.raises(InvalidFileError):
            parse_cv("/tmp/does_not_exist_xyz.pdf")

    def test_error_message_mentions_format(self):
        """The error message should describe the file format issue."""
        txt_path = str(FIXTURES / "not_a_pdf.txt")
        with pytest.raises(InvalidFileError, match=r"\.txt|PDF|format"):
            parse_cv(txt_path)


# ---------------------------------------------------------------------------
# Requirement 1.4 — password-protected PDF raises UnreadablePDFError
# ---------------------------------------------------------------------------

class TestUnreadablePDFError:
    def test_password_protected_pdf_raises_unreadable_error(self):
        """A password-protected PDF must raise UnreadablePDFError (Requirement 1.4)."""
        pdf_path = str(FIXTURES / "password_protected.pdf")
        with pytest.raises(UnreadablePDFError):
            parse_cv(pdf_path)


# ---------------------------------------------------------------------------
# Requirement 1.1 — skills extracted from a valid CV PDF
# ---------------------------------------------------------------------------

class TestSkillExtraction:
    def test_sample_cv_returns_cvprofile(self):
        """parse_cv on a valid PDF should return a CVProfile (Requirement 1.1)."""
        expected_skills = ["Python", "FastAPI", "Docker"]
        mock_profile = _make_mock_profile(expected_skills)

        with patch("freelance_agent.cv_parser._extract_sections_with_llm", return_value=MagicMock(
            name="John Doe",
            skills=expected_skills,
            experience=["Senior Software Engineer at Acme Corp"],
            education=["BSc Computer Science"],
            languages=["English"],
            summary="Experienced backend engineer.",
        )):
            result = parse_cv(str(FIXTURES / "sample_cv.pdf"))

        assert isinstance(result, CVProfile)

    def test_sample_cv_skills_are_present(self):
        """Skills returned by the parser should be a non-empty list (Requirement 1.1)."""
        expected_skills = ["Python", "FastAPI", "Docker"]

        with patch("freelance_agent.cv_parser._extract_sections_with_llm", return_value=MagicMock(
            name="John Doe",
            skills=expected_skills,
            experience=["Senior Software Engineer"],
            education=["BSc CS"],
            languages=["English"],
            summary="Summary.",
        )):
            result = parse_cv(str(FIXTURES / "sample_cv.pdf"))

        assert len(result.skills) > 0
        for skill in expected_skills:
            assert skill in result.skills

    def test_raw_text_is_populated(self):
        """CVProfile.raw_text should contain text extracted from the PDF."""
        with patch("freelance_agent.cv_parser._extract_sections_with_llm", return_value=MagicMock(
            name="John Doe",
            skills=["Python"],
            experience=[],
            education=[],
            languages=[],
            summary="",
        )):
            result = parse_cv(str(FIXTURES / "sample_cv.pdf"))

        assert isinstance(result.raw_text, str)
        assert len(result.raw_text) > 0
