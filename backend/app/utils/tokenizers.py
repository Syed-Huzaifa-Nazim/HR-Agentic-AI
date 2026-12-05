from __future__ import annotations

import math
import os
import re
import threading
from functools import lru_cache
from typing import Dict, List

SAFETY_FACTOR = 1.15
ARABIC_URDU_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")


@lru_cache(maxsize=2)
def _get_tiktoken_encoding():
    if os.environ.get("APP_ENV") == "test" or os.environ.get("TIKTOKEN_OFFLINE") == "true":
        return None
    result = [None]

    def _load():
        try:
            import tiktoken

            result[0] = tiktoken.get_encoding("cl100k_base")
        except Exception:
            result[0] = None

    t = threading.Thread(target=_load, daemon=True)
    t.start()
    t.join(timeout=1.5)
    return result[0]


def heuristic_token_count(text: str) -> int:
    if not text:
        return 0
    arabic_chars = len(ARABIC_URDU_RE.findall(text))
    total_chars = len(text)
    if arabic_chars > total_chars * 0.2:
        raw = math.ceil(total_chars / 2.2)
    else:
        raw = math.ceil(total_chars / 3.2)
    return max(1, math.ceil(raw * SAFETY_FACTOR))


def count_tokens(text: str, provider: str = "", model: str = "") -> int:
    if not text:
        return 0
    enc = _get_tiktoken_encoding()
    if enc is not None:
        try:
            base = len(enc.encode(text))
            if ARABIC_URDU_RE.search(text):
                return math.ceil(base * 1.15)
            return max(1, base)
        except Exception:
            pass
    return heuristic_token_count(text)


def truncate_to_tokens(text: str, max_tokens: int) -> str:
    if not text or max_tokens <= 0:
        return ""
    if count_tokens(text) <= max_tokens:
        return text
    lo, hi = 0, len(text)
    best = ""
    while lo <= hi:
        mid = (lo + hi) // 2
        candidate = text[:mid]
        if count_tokens(candidate) <= max_tokens:
            best = candidate
            lo = mid + 1
        else:
            hi = mid - 1
    return best.rstrip()


def truncate_middle(text: str, max_tokens: int) -> str:
    if not text or count_tokens(text) <= max_tokens:
        return text
    marker = "\n[…truncated…]\n"
    marker_toks = count_tokens(marker)
    budget = max(20, max_tokens - marker_toks)
    half = budget // 2
    head = truncate_to_tokens(text, half)
    rev_tail = truncate_to_tokens(text[::-1], budget - half)[::-1]
    return f"{head}{marker}{rev_tail}"


def section_aware_truncate_resume(sections: Dict[str, str], raw_text: str, max_tokens: int = 6000) -> str:
    """Keep Experience, Projects, and Skills first when truncating long resumes."""
    if count_tokens(raw_text) <= max_tokens:
        return raw_text
    priority_order = ["experience", "projects", "skills", "summary", "education", "other"]
    selected: List[str] = []
    remaining = max_tokens
    for sec in priority_order:
        content = (sections.get(sec) or "").strip()
        if not content:
            continue
        block = f"## {sec.upper()}\n{content}"
        tok = count_tokens(block)
        if tok <= remaining:
            selected.append(block)
            remaining -= tok
        elif remaining > 80:
            selected.append(truncate_to_tokens(block, remaining))
            remaining = 0
            break
    if not selected:
        return truncate_to_tokens(raw_text, max_tokens)
    return "\n\n".join(selected)
