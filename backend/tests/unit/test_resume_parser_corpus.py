from __future__ import annotations

import io
import zipfile

import pytest
from docx import Document
from reportlab.pdfgen import canvas

from app.core.errors import PayloadTooLargeError, UnsupportedMediaTypeError, ValidationError
from app.services.resume_parser import parse_resume_bytes
from app.utils.file_validation import validate_resume_upload


def _make_pdf(pages_lines: list[list[str]]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for lines in pages_lines:
        y = 750
        for ln in lines:
            c.drawString(50, y, ln)
            y -= 18
        c.showPage()
    c.save()
    return buf.getvalue()


def _make_docx(paragraphs: list[str], table_rows: list[list[str]] | None = None) -> bytes:
    doc = Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    if table_rows:
        tbl = doc.add_table(rows=len(table_rows), cols=len(table_rows[0]))
        for r_i, row in enumerate(table_rows):
            for c_i, val in enumerate(row):
                tbl.cell(r_i, c_i).text = val
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_resume_corpus_valid_pdf_and_repeated_header_removal():
    pdf_bytes = _make_pdf([
        ["CONFIDENTIAL RESUME HEADER", "EXPERIENCE", "Led migration of billing service to AWS ECS cutting cost by 30% using Terraform and Docker.", "Built FastAPI microservices and PostgreSQL pipelines for 500k monthly invoices."],
        ["CONFIDENTIAL RESUME HEADER", "SKILLS", "Python, FastAPI, PostgreSQL, AWS ECS, Docker, Terraform, Redis, CI/CD, Git, Pytest."],
    ])
    val = validate_resume_upload(pdf_bytes, "resume.pdf", "application/pdf")
    assert val.ext == "pdf"
    parsed = parse_resume_bytes(pdf_bytes, "pdf")
    assert not parsed.needs_ocr
    assert "CONFIDENTIAL RESUME HEADER" not in parsed.clean_text
    assert "experience" in parsed.sections


def test_resume_corpus_valid_docx_with_tables():
    docx_bytes = _make_docx(
        [
            "EXPERIENCE",
            "Senior Python Engineer building scalable FastAPI APIs, PostgreSQL schemas, and distributed event-driven systems for enterprise fintech teams.",
            "Led cloud migration to AWS ECS with Docker and Terraform, reducing infrastructure latency by 35% and improving deployment reliability.",
        ],
        [["Skill", "Level"], ["Python / FastAPI", "Expert"], ["AWS ECS / Docker", "Advanced"]],
    )
    val = validate_resume_upload(docx_bytes, "cv.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    assert val.ext == "docx"
    parsed = parse_resume_bytes(docx_bytes, "docx")
    assert not parsed.needs_ocr
    assert "Python / FastAPI" in parsed.clean_text


def test_resume_corpus_scanned_pdf_needs_ocr():
    blank_pdf = _make_pdf([[""]])
    validate_resume_upload(blank_pdf, "scan.pdf", "application/pdf")
    parsed = parse_resume_bytes(blank_pdf, "pdf")
    assert parsed.needs_ocr is True


def test_resume_corpus_rejections():
    # Renamed exe -> pdf
    with pytest.raises(ValidationError):
        validate_resume_upload(b"MZ\x90\x00not a pdf", "evil.pdf", "application/pdf")

    # Unsupported extension
    with pytest.raises(UnsupportedMediaTypeError):
        validate_resume_upload(b"hello world", "notes.txt", "text/plain")

    # Oversized > 5MB
    with pytest.raises(PayloadTooLargeError):
        validate_resume_upload(b"%PDF-1.4\n" + b"0" * (6 * 1024 * 1024), "big.pdf", "application/pdf")

    # Over 10 pages
    long_pdf = _make_pdf([["Page content line"] for _ in range(11)])
    with pytest.raises(ValidationError):
        validate_resume_upload(long_pdf, "long.pdf", "application/pdf")

    # Corrupted PDF
    with pytest.raises(ValidationError):
        validate_resume_upload(b"%PDF-1.4\ncorrupted-junk", "bad.pdf", "application/pdf")

    # Plain ZIP renamed to .docx (missing word/document.xml)
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w") as zf:
        zf.writestr("hello.txt", "not a docx")
    with pytest.raises(ValidationError):
        validate_resume_upload(zbuf.getvalue(), "fake.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
