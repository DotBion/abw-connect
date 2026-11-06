"""Claim verification. A matching quote proves the source, not the claim.

1. The quote must be a substring of the stored source text (whitespace/case-insensitive;
   straight/curly and single/double quotes and apostrophes are treated as equivalent).
2. Every count, date fragment, and every period word in the claim must also appear in the quoted span.
A claim failing either check is dropped.
"""
from __future__ import annotations

import re

from .textnorm import NUM_WORDS, norm, squash

PERIODS = {
    "day": ["day"],
    "week": ["week"],
    "month": ["month"],
    "year": ["year"],
    "hour": ["hour"],
    "minute": ["minute"],
    "night": ["night"],
}


def _numbers(s: str) -> set[str]:
    s = squash(s)
    out: set[str] = set()
    for d in re.findall(r"(?<![\w.])(\d+(?:\.\d+)?)", s):
        out.add(d)
    for w, v in NUM_WORDS.items():
        if w in ("single", "once"):
            continue
        if re.search(rf"\b{w}\b", s):
            out.add(str(v))
    return out


def _periods(s: str) -> set[str]:
    s = squash(s)
    found: set[str] = set()
    for p in ("minute", "hour", "day", "night", "week", "month", "year"):
        if re.search(rf"\b{p}s?\b", s):
            found.add(p)
    return found


def locate(quote: str, page_text: str) -> tuple[int, int] | None:
    """Return (start, end) of quote inside page_text, or None."""
    words = re.findall(r"\S+", norm(quote).strip())
    if not words:
        return None
    pat = r"\s+".join(re.escape(w) for w in words)
    m = re.search(pat, norm(page_text), re.I)
    return (m.start(), m.end()) if m else None


def verify(claim_text: str, quote: str, page_text: str):
    """Return (ok, reason, span)."""
    if not quote or not page_text:
        return False, "missing quote or page", None
    span = locate(norm(quote), page_text)
    if span is None:
        return False, "quote is not a substring of the stored source text", None
    q_nums, c_nums = _numbers(quote), _numbers(claim_text)
    missing = c_nums - q_nums
    if missing:
        return False, f"claim states count(s) {sorted(missing)} not in the quoted span", span
    q_per = _periods(quote)
    for p in _periods(claim_text):
        allowed = PERIODS.get(p, [p])
        if not any(a in q_per for a in allowed):
            return (
                False,
                f"claim uses period '{p}' but the quoted span says {sorted(q_per) or 'no period'}",
                span,
            )
    return True, "ok", span


def verify_summary(summary: str, quotes: list[str]):
    """The direct-answer summary may only use facts from verified claims."""
    if not summary:
        return False, "empty summary"
    if not quotes:
        return False, "no verified claims to support the summary"
    q_nums = set().union(*(_numbers(q) for q in quotes))
    missing = _numbers(summary) - q_nums
    if missing:
        return False, f"summary states count(s) {sorted(missing)} not in any verified claim"
    q_per = set().union(*(_periods(q) for q in quotes))
    for p in _periods(summary):
        allowed = PERIODS.get(p, [p])
        if not any(a in q_per for a in allowed):
            return False, f"summary uses period '{p}' not in any verified claim ({sorted(q_per) or 'none'})"
    return True, "ok"
