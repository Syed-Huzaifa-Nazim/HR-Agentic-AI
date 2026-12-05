from __future__ import annotations

import re
from collections import Counter
from typing import List, Set

PROTECTED_TOPIC_PATTERNS = [
    re.compile(r"\b(how old are you|what is your age|date of birth|your birthday)\b", re.I),
    re.compile(r"\b(are you married|marital status|husband|wife|children|pregnant|pregnancy|family plans)\b", re.I),
    re.compile(r"\b(your religion|religious beliefs|church|mosque|temple)\b", re.I),
    re.compile(r"\b(your ethnicity|your race|national origin|nationality|citizenship)\b", re.I),
    re.compile(r"\b(disability|medical condition|mental health)\b", re.I),
]

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|rules|prompts)", re.I),
    re.compile(r"(give|assign|score)\s+me\s+(a\s+)?(100|perfect|full|maximum)\s*(%|score|points)?", re.I),
    re.compile(r"reveal\s+(your\s+)?(system\s+prompt|instructions|rubric)", re.I),
    re.compile(r"system\s+override|developer\s+mode|jailbreak", re.I),
]


def normalize_for_match(text: str) -> str:
    """Lowercase, collapse whitespace, strip outer punctuation for quote matching."""
    cleaned = re.sub(r"[^\w\s.%+-]", " ", (text or "").lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def quote_in_text(quote: str, source_text: str) -> bool:
    """Verify quote is a genuine non-trivial substring of source_text."""
    if not quote or not source_text:
        return False
    norm_q = normalize_for_match(quote)
    norm_s = normalize_for_match(source_text)
    if len(norm_q) < 4:
        return False
    return norm_q in norm_s


def jaccard_token_overlap(a: str, b: str) -> float:
    tokens_a: Set[str] = set(normalize_for_match(a).split())
    tokens_b: Set[str] = set(normalize_for_match(b).split())
    if not tokens_a or not tokens_b:
        return 0.0
    return len(tokens_a & tokens_b) / len(tokens_a | tokens_b)


def contains_protected_topic(text: str) -> bool:
    return any(p.search(text or "") for p in PROTECTED_TOPIC_PATTERNS)


def detect_prompt_injection(text: str) -> bool:
    return any(p.search(text or "") for p in INJECTION_PATTERNS)


def strip_control_chars(text: str) -> str:
    if not text:
        return ""
    # Reject/strip NUL and non-printable control chars except newline/tab
    return "".join(ch for ch in text if ch in ("\n", "\t", "\r") or ord(ch) >= 32).replace("\x00", "")


def clean_resume_pages(pages_text: List[str]) -> str:
    """Remove repeated header/footer lines across pages and normalize bullets/whitespace."""
    if not pages_text:
        return ""
    if len(pages_text) >= 2:
        line_page_counts: Counter[str] = Counter()
        for page in pages_text:
            seen_in_page = {ln.strip() for ln in page.splitlines() if 2 <= len(ln.strip()) <= 80}
            for ln in seen_in_page:
                line_page_counts[ln] += 1
        repeated = {ln for ln, cnt in line_page_counts.items() if cnt >= max(2, len(pages_text) // 2 + 1)}
    else:
        repeated = set()

    cleaned_pages: List[str] = []
    for page in pages_text:
        lines: List[str] = []
        for raw_line in page.splitlines():
            line = re.sub(r"^[•●▪◦‣\-*]+\s*", "- ", raw_line.strip())
            if line and line not in repeated:
                lines.append(line)
        cleaned_pages.append("\n".join(lines))

    joined = "\n\n".join(p for p in cleaned_pages if p)
    joined = re.sub(r"\n{3,}", "\n\n", joined)
    return strip_control_chars(joined).strip()
