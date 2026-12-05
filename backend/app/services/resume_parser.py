from __future__ import annotations

import io
import re
from dataclasses import dataclass
from typing import Dict, List

import pdfplumber
from docx import Document
from pypdf import PdfReader

from app.utils.text_clean import clean_resume_pages, strip_control_chars
from app.utils.tokenizers import count_tokens, section_aware_truncate_resume

SECTION_HEADINGS = {
    "experience": ("experience", "work experience", "employment", "career history", "professional experience"),
    "projects": ("projects", "key projects", "personal projects"),
    "skills": ("skills", "technical skills", "core competencies", "technologies"),
    "education": ("education", "academic background", "qualifications"),
    "summary": ("summary", "profile", "objective", "about"),
}


@dataclass
class ParsedResume:
    clean_text: str
    truncated_text: str
    sections: Dict[str, str]
    char_count: int
    token_estimate: int
    needs_ocr: bool


def _detect_sections(text: str) -> Dict[str, str]:
    buckets: Dict[str, List[str]] = {
        "summary": [],
        "experience": [],
        "projects": [],
        "skills": [],
        "education": [],
        "other": [],
    }
    current = "other"
    for line in text.splitlines():
        norm = re.sub(r"[:\-_#*]+", "", line.strip().lower())
        matched = None
        if len(norm) <= 40:
            for sec, aliases in SECTION_HEADINGS.items():
                if norm in aliases:
                    matched = sec
                    break
        if matched:
            current = matched
        else:
            buckets[current].append(line)
    return {k: "\n".join(v).strip() for k, v in buckets.items() if v}


def parse_resume_bytes(data: bytes, ext: str) -> ParsedResume:
    pages: List[str] = []
    if ext == "pdf":
        try:
            with pdfplumber.open(io.BytesIO(data)) as pdf:
                for page in pdf.pages:
                    pages.append(page.extract_text() or "")
        except Exception:
            pages = []
        # Fallback to pypdf if pdfplumber got too little text
        if sum(len(p.strip()) for p in pages) < 100:
            try:
                reader = PdfReader(io.BytesIO(data))
                pypdf_pages = [(pg.extract_text() or "") for pg in reader.pages]
                if sum(len(p.strip()) for p in pypdf_pages) > sum(len(p.strip()) for p in pages):
                    pages = pypdf_pages
            except Exception:
                pass
        clean = clean_resume_pages(pages)
    elif ext == "docx":
        doc = Document(io.BytesIO(data))
        parts: List[str] = []
        for para in doc.paragraphs:
            if para.text and para.text.strip():
                parts.append(para.text.strip())
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
        clean = strip_control_chars("\n".join(parts)).strip()
    else:
        clean = ""

    char_count = len(clean)
    needs_ocr = char_count < 200
    sections = _detect_sections(clean) if clean else {}
    truncated = section_aware_truncate_resume(sections, clean, max_tokens=6000) if clean else ""
    tok_est = count_tokens(truncated)
    return ParsedResume(
        clean_text=clean,
        truncated_text=truncated,
        sections=sections,
        char_count=char_count,
        token_estimate=tok_est,
        needs_ocr=needs_ocr,
    )
