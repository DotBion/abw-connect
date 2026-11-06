"""Claim verification. A matching quote proves the source, not the claim.

1. The quote must correspond to a contiguous span of the stored/retrieved source
   (punctuation, quote style, whitespace, case, and short source-label prefixes
   are ignored; the published quote is snapped back to the source wording).
2. Every count, date fragment, and every period word in the claim must also appear in the quoted span.
A claim failing either check is dropped.
"""
from __future__ import annotations

import re

from .index import STOP as INDEX_STOP
from .textnorm import NUM_WORDS, content_tokens, norm, squash, tokenize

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

# Function/domain words ignored when checking that a claim's facts appear in its span.
_CLAIM_LIGHT = INDEX_STOP | {
    "must", "will", "may", "grant", "grantee", "abw", "aws", "program", "covers",
    "cover", "including", "include", "includes", "included", "receive", "following",
    "benefits", "benefit", "package", "all", "builders", "welcome", "official",
    "terms", "applicant", "selected",
}

# Same-fact paraphrases (airfare/flight), not retrieval expansions (cover→hotel).
_SYNONYM = {
    "airfare": ["flight", "roundtrip"],
    "flight": ["airfare", "roundtrip"],
    "roundtrip": ["flight", "airfare"],
    "lodging": ["hotel", "accommodations"],
    "hotel": ["lodging", "accommodations"],
    "accommodations": ["hotel", "lodging"],
    "ticket": ["pass"],
    "pass": ["ticket"],
    "minutes": ["time"],
    "venues": ["properties", "venue"],
    "properties": ["venues", "venue"],
    "venue": ["venues", "properties"],
}

_BULLET_CONT = re.compile(r'\s*["\')]*\s*:?\s*(?:;|,|and)?\s*(?:[\-•*]|\d+\.)\s+[^\n]+')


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
    # Live grant_03/17: Nova prepended the list intro to a later bullet, skipping
    # items in between. Keep the quote's *suffix* (never drop trailing content
    # words — that accepted Program Perks / it's vs its).
    min_keep = 5
    for drop in range(1, max(1, len(q) - min_keep + 1)):
        rest = q[drop:]
        if len(rest) < min_keep:
            break
        span = _find_seq(rest, page_toks) or _find_flex(rest, page_toks)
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


def expand_list_span(page_text: str, span: tuple[int, int]) -> tuple[int, int]:
    """If the match is a list header or bullet, include following sibling bullets only.

    Does not walk into the next legal paragraph. Caps length so Terms dumps stay out.
    """
    start, end = span
    if not page_text or end >= len(page_text):
        return span
    head = page_text[start:end]
    looks_list = (
        head.rstrip().endswith((":", ";", ","))
        or "following" in head.lower()
        or bool(re.search(r"[\-•*]\s+\S", head))
    )
    if not looks_list:
        return span
    i = end
    while i < len(page_text):
        m = _BULLET_CONT.match(page_text, i)
        if not m:
            break
        if (m.end() - start) > 800:
            break
        i = m.end()
    return (start, i) if i > end else span


def align_quote(quote: str, page_text: str) -> tuple[str | None, tuple[int, int] | None]:
    """If quote matches a source span, return the verbatim source slice and span."""
    span = locate(quote, page_text)
    if span is None:
        return None, None
    span = expand_list_span(page_text, span)
    return page_text[span[0] : span[1]], span


def _distinctive_claim_toks(text: str) -> set[str]:
    return {
        t[0]
        for t in content_tokens(text or "")
        if t[0] not in _CLAIM_LIGHT and not _is_label_tok(t[0]) and not t[0].isdigit()
    }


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
    need = _distinctive_claim_toks(claim_text)
    have = {t[0] for t in content_tokens(snapped)}
    if need and not (need & have):
        return False, "claim wording is not supported by the quoted span", span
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


def _focus_tokens(text: str) -> set[str]:
    toks = set(tokenize(text or ""))
    out: set[str] = set()
    for t in toks:
        if t in _CLAIM_LIGHT or len(t) < 4:
            continue
        out.add(t)
        for e in _SYNONYM.get(t, []):
            if e not in _CLAIM_LIGHT:
                out.add(e)
    return out


def relevant_verified_claims(question: str, claims: list[dict]) -> list[dict]:
    """Claims whose facts the question is asking about.

    A broad coverage question keeps every verified claim. A narrowed question
    (airfare only, deadline only) keeps claims that overlap the question so a
    flight-only ask does not require hotel.
    """
    qf = _focus_tokens(question)
    scored: list[tuple[dict, bool]] = []
    for c in claims or []:
        cf = _focus_tokens((c.get("text") or "") + " " + (c.get("quote") or ""))
        scored.append((c, bool(qf & cf)))
    named = [c for c, hit in scored if hit]
    if qf and named:
        return named
    return [c for c, _ in scored]


def omitted_claim_texts(question: str, summary: str, claims: list[dict]) -> list[str]:
    scoped = relevant_verified_claims(question, claims)
    if not scoped:
        return []
    foci = [_focus_tokens(c.get("text") or "") for c in scoped]
    boilerplate = set.intersection(*foci) if foci else set()
    s_all = _focus_tokens(summary)
    omitted = []
    for c, focus in zip(scoped, foci):
        need = focus - boilerplate
        if not need:
            continue
        if not (need & s_all):
            omitted.append((c.get("text") or "")[:160])
    return omitted


def summary_covers_question(question: str, summary: str, claims: list[dict]) -> tuple[bool, str]:
    """Each in-scope verified claim must contribute at least one distinctive fact."""
    omitted = omitted_claim_texts(question, summary, claims)
    if omitted:
        return False, "summary omits verified facts that answer the question"
    return True, "ok"
