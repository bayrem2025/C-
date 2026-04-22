"""Shared pytest fixtures for the freelance-agent test suite."""

import struct
import zlib
from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _make_minimal_pdf(text: str) -> bytes:
    """Build a minimal single-page PDF containing *text* using raw PDF syntax.

    This avoids any dependency on reportlab / fpdf2 while producing a file
    that pdfplumber can read correctly.
    """
    # Encode the text as a PDF string literal (escape parentheses/backslashes)
    safe = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    # Build the content stream
    stream_content = (
        "BT\n"
        "/F1 12 Tf\n"
        "50 750 Td\n"
        f"({safe}) Tj\n"
        "ET\n"
    ).encode()

    # We'll collect byte offsets for the cross-reference table
    offsets: list[int] = []
    body = b""

    def add_obj(obj_bytes: bytes) -> int:
        """Append an object to *body*, record its offset, return object number."""
        nonlocal body
        obj_num = len(offsets) + 1
        offsets.append(len(body))
        body += obj_bytes
        return obj_num

    # Object 1 — Catalog
    catalog_obj = b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
    offsets.append(len(body))
    body += catalog_obj

    # Object 2 — Pages
    pages_obj = b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
    offsets.append(len(body))
    body += pages_obj

    # Object 3 — Page
    page_obj = (
        b"3 0 obj\n"
        b"<< /Type /Page /Parent 2 0 R\n"
        b"   /MediaBox [0 0 612 792]\n"
        b"   /Contents 4 0 R\n"
        b"   /Resources << /Font << /F1 5 0 R >> >> >>\n"
        b"endobj\n"
    )
    offsets.append(len(body))
    body += page_obj

    # Object 4 — Content stream
    stream_len = len(stream_content)
    content_obj = (
        f"4 0 obj\n<< /Length {stream_len} >>\nstream\n".encode()
        + stream_content
        + b"\nendstream\nendobj\n"
    )
    offsets.append(len(body))
    body += content_obj

    # Object 5 — Font
    font_obj = (
        b"5 0 obj\n"
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\n"
        b"endobj\n"
    )
    offsets.append(len(body))
    body += font_obj

    # Header
    header = b"%PDF-1.4\n"
    # Shift all offsets by header length
    xref_offset = len(header) + len(body)
    shifted = [o + len(header) for o in offsets]

    # Cross-reference table
    num_objs = len(offsets)
    xref = f"xref\n0 {num_objs + 1}\n0000000000 65535 f \n".encode()
    for off in shifted:
        xref += f"{off:010d} 00000 n \n".encode()

    trailer = (
        f"trailer\n<< /Size {num_objs + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n"
    ).encode()

    return header + body + xref + trailer


@pytest.fixture(scope="session", autouse=True)
def create_fixtures():
    """Create fixture files used by CV_Parser unit tests."""
    FIXTURES_DIR.mkdir(exist_ok=True)

    # --- sample_cv.pdf ---
    cv_text = (
        "John Doe  |  john.doe@example.com\n\n"
        "SKILLS\n"
        "Python, FastAPI, REST APIs, Docker, PostgreSQL, Machine Learning\n\n"
        "EXPERIENCE\n"
        "Senior Software Engineer at Acme Corp (2020-2024)\n"
        "Backend Developer at StartupXYZ (2018-2020)\n\n"
        "EDUCATION\n"
        "BSc Computer Science, University of Example (2018)\n\n"
        "LANGUAGES\n"
        "English (fluent), French (intermediate)\n"
    )
    sample_pdf_path = FIXTURES_DIR / "sample_cv.pdf"
    sample_pdf_path.write_bytes(_make_minimal_pdf(cv_text))

    # --- not_a_pdf.txt ---
    txt_path = FIXTURES_DIR / "not_a_pdf.txt"
    txt_path.write_text("This is a plain text file, not a PDF.\n")

    # --- password_protected.pdf ---
    # A minimal PDF that pdfplumber will fail to open due to encryption marker.
    # We embed the /Encrypt dictionary so pdfplumber detects it as encrypted.
    encrypted_pdf = (
        b"%PDF-1.4\n"
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        b"2 0 obj\n<< /Type /Pages /Kids [] /Count 0 >>\nendobj\n"
        b"xref\n0 3\n"
        b"0000000000 65535 f \n"
        b"0000000009 00000 n \n"
        b"0000000058 00000 n \n"
        b"trailer\n<< /Size 3 /Root 1 0 R "
        b"/Encrypt << /Filter /Standard /V 1 /R 2 "
        b"/O (owner) /U (user) /P -4 >> >>\n"
        b"startxref\n110\n%%EOF\n"
    )
    (FIXTURES_DIR / "password_protected.pdf").write_bytes(encrypted_pdf)
