"""Claim verification. A matching quote proves the source, not the claim.

1. The quote must correspond to a contiguous span of the stored/retrieved source
   (punctuation, quote style, whitespace, case, and short source-label prefixes
   are ignored; the published quote is snapped back to the source wording).
2. Every count, date fragment, and every period word in the claim must also appear in the quoted span.
A claim failing either check is dropped.
"""
from __future__ import annotations

import re

from .textnorm import NUM_WORDS, content_tokens, norm, squash

PERIODS = {
    "day": ["day"],
    "week": ["week"],
    "month": ["month"],
    "year": ["year"],
    "hour": ["hour"],
    "minute": ["minute"],
    "night": ["night"],
}

# Leading tokens the model often prepends when copying evidence.
_LABEL_TOKS = {
    "section",
    "part",
    "clause",
    "source",
    "passage",
    "quote",
    "excerpt",
    "unit",
    "according",
    "official",
    "from",
    "per",
    "see",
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


def _is_label_tok(tok: str) -> bool:
    if tok in _LABEL_TOKS:
        return True
    return bool(re.fullmatch(r"p\d+", tok) or re.fullmatch(r"u\d+", tok))


def _strip_source_prefix(toks: list[tuple[str, int, int]]) -> list[tuple[str, int, int]]:
    """Drop [P1.U3] / Section 1.4 / 'according to the terms' prefixes, keep the evidence."""
    i = 0
    n = len(toks)
    while i < n - 3:
        t = toks[i][0]
        if _is_label_tok(t):
            i += 1
            continue
        if t.isdigit() and i > 0 and (_is_label_tok(toks[i - 1][0]) or toks[i - 1][0].isdigit()):
            i += 1
            continue
        break
    return toks[i:]


def _strip_source_suffix(toks: list[tuple[str, int, int]]) -> list[tuple[str, int, int]]:
    """Drop trailing source labels such as (P1) that the model sometimes appends."""
    n = len(toks)
    i = n
    while i > 3:
        t = toks[i - 1][0]
        if _is_label_tok(t):
            i -= 1
            continue
        if t.isdigit() and i >= 2 and (_is_label_tok(toks[i - 2][0]) or toks[i - 2][0].isdigit()):
            i -= 1
            continue
        break
    return toks[:i]


# Connectives the model sometimes drops from a long multi-bullet quote. Never skip
# numbers or content words — only these short grammatical tokens.
_OPTIONAL_TOKS = {"and", "or", "the", "a", "an"}


def _find_seq(needle: list[str], page_toks: list[tuple[str, int, int]]) -> tuple[int, int] | None:
    if not needle:
        return None
    hay = [t[0] for t in page_toks]
    n = len(needle)
    for i in range(0, len(hay) - n + 1):
        if hay[i : i + n] == needle:
            return (page_toks[i][1], page_toks[i + n - 1][2])
    return None


def _find_flex(needle: list[str], page_toks: list[tuple[str, int, int]]) -> tuple[int, int] | None:
    """Match content tokens allowing optional connectives in the source or quote.

    Used when a long quote is otherwise verbatim but omitted 'and' before a bullet.
    Every non-optional quote token must still appear, in order, so altered wording
    and changed numbers still fail.
    """
    need = [t for t in needle if t not in _OPTIONAL_TOKS]
    if len(need) < 4:
        return None
    hay = [t[0] for t in page_toks]
    n = len(need)
    for i, tok in enumerate(hay):
        if tok != need[0]:
            continue
        j = i
        k = 0
        while j < len(hay) and k < n:
            if hay[j] == need[k]:
                k += 1
                j += 1
            elif hay[j] in _OPTIONAL_TOKS:
                j += 1
            else:
                break
        if k == n:
            return (page_toks[i][1], page_toks[j - 1][2])
    return None


def locate(quote: str, page_text: str) -> tuple[int, int] | None:
    """Return (start, end) of quote inside page_text, or None.

    Matching is on alphanumeric token sequence so quote-style, bullets, and
    other punctuation cannot reject otherwise identical evidence. Offsets are
    in the original page string so the span can be copied back verbatim.
    """
    if not quote or not page_text:
        return None
    page_toks = content_tokens(page_text)
    quote_toks = _strip_source_suffix(_strip_source_prefix(content_tokens(quote)))
    if not quote_toks or not page_toks:
        return None
    q = [t[0] for t in quote_toks]
    span = _find_seq(q, page_toks)
    if span:
        return span
    span = _find_flex(q, page_toks)
    if span:
        return span
    # Whitespace/case path for odd spacing that still shares punctuation-bearing words.
    words = re.findall(r"\S+", norm(quote).strip())
    if not words:
        return None
    pat = r"\s+".join(re.escape(w) for w in words)
    m = re.search(pat, norm(page_text), re.I)
    if not m:
        return None
    # Map the normed match back via tokens of the quote remainder.
    return _find_seq(q, page_toks)


def align_quote(quote: str, page_text: str) -> tuple[str | None, tuple[int, int] | None]:
    """If quote matches a source span, return the verbatim source slice and span."""
    span = locate(quote, page_text)
    if span is None:
        return None, None
    return page_text[span[0] : span[1]], span


def verify(claim_text: str, quote: str, page_text: str):
    """Return (ok, reason, span). On success, span is in page_text coordinates."""
    if not quote or not page_text:
        return False, "missing quote or page", None
    snapped, span = align_quote(quote, page_text)
    if snapped is None or span is None:
        return False, "quote is not a substring of the stored source text", None
    q_nums, c_nums = _numbers(snapped), _numbers(claim_text)
    missing = c_nums - q_nums
    if missing:
        return False, f"claim states count(s) {sorted(missing)} not in the quoted span", span
    q_per = _periods(snapped)
    for p in _periods(claim_text):
        allowed = PERIODS.get(p, [p])
        if not any(a in q_per for a in allowed):
            return (
                False,
                f"claim uses period '{p}' but the quoted span says {sorted(q_per) or 'no period'}",
                span,
            )
    return True, "ok", span


# Coverage nouns a summary must not mention unless a verified claim still has them.
_SUMMARY_MARKERS = (
    ("hotel", ("hotel",)),
    ("flight", ("flight", "roundtrip")),
    ("conference pass", ("conference pass",)),
)


def verify_summary(summary: str, quotes: list[str], claim_texts: list[str] | None = None):
    """The direct-answer summary may only use facts from verified claims."""
    if not summary:
        return False, "empty summary"
    if not quotes and not claim_texts:
        return False, "no verified claims to support the summary"
    q_nums = set().union(*(_numbers(q) for q in quotes)) if quotes else set()
    missing = _numbers(summary) - q_nums
    if missing:
        return False, f"summary states count(s) {sorted(missing)} not in any verified claim"
    q_per = set().union(*(_periods(q) for q in quotes)) if quotes else set()
    for p in _periods(summary):
        allowed = PERIODS.get(p, [p])
        if not any(a in q_per for a in allowed):
            return False, f"summary uses period '{p}' not in any verified claim ({sorted(q_per) or 'none'})"
    blob = " ".join([*(quotes or []), *(claim_texts or [])]).lower()
    s = summary.lower()
    for label, needles in _SUMMARY_MARKERS:
        if any(n in s for n in needles) and not any(n in blob for n in needles):
            return False, f"summary mentions {label} not present in any verified claim"
    return True, "ok"
