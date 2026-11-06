"""Display-side helpers. Never invent facts; only rearrange verified claims/notes."""
from __future__ import annotations

import re

from .resolver import DATE_RE, MONTHS

MONTH_DATE = re.compile(
    r"\b(?:January|February|March|April|May|June|July|August|September|October|"
    r"November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.?\s+"
    r"\d{1,2}(?:st|nd|rd|th)?(?:,\s*\d{4})?\b",
    re.I,
)


def date_mentions(*texts: str) -> list[str]:
    """Distinct calendar-date phrases, first-seen order, not retrieval-score order."""
    found: list[str] = []
    seen: set[str] = set()
    for t in texts:
        for m in MONTH_DATE.finditer(t or ""):
            raw = re.sub(r"\s+", " ", m.group(0)).strip()
            key = raw.lower().rstrip(".")
            if key not in seen:
                seen.add(key)
                found.append(raw)
    return found


def _day_number(phrase: str) -> int | None:
    m = re.search(r"\d{1,2}", phrase)
    return int(m.group(0)) if m else None


_START_CTX = re.compile(
    r"(starting on|starts on|start on|accepted starting|kickoff|badge pickup)",
    re.I,
)
_DEADLINE_CTX = re.compile(
    r"(deadline|must be received|received by|requests must)",
    re.I,
)

_DUMP_MARKERS = re.compile(
    r"(limitation of liability|disclaimer|severability|you are not an employee|"
    r"specially designated nationals|aggregate liability|section 1\.\d|"
    r"these \"terms\"|terms & conditions|#{2,}|1\.\d\s+termination)",
    re.I,
)


def llm_answer_is_dump(text: str | None) -> bool:
    """True when the model pasted retrieved passages instead of a short answer."""
    s = (text or "").strip()
    if not s:
        return False
    if len(s) > 650:
        return True
    if s.count("\n") >= 4:
        return True
    if _DUMP_MARKERS.search(s) and len(s) > 280:
        return True
    return False


def _window_around(text: str, start: int, end: int, pad: int = 90) -> str:
    return (text or "")[max(0, start - pad) : end + pad]


def is_start_not_deadline(text: str, start: int, end: int) -> bool:
    """True for 'starting on Nov. 29' windows that are not a request deadline."""
    win = _window_around(text, start, end)
    return bool(_START_CTX.search(win) and not _DEADLINE_CTX.search(win))


def phrase_for_date_fact(text: str, fact: tuple) -> str | None:
    """Return the source wording of (date, month, day, year) in text, or None.

    Prefer deadline wording. Skip event-start / 'accepted starting' mentions so a
    Nov. 29 kickoff is never presented as the conflicting accessibility deadline.
    """
    if not fact or fact[0] != "date":
        return None
    month, day = fact[1], fact[2]
    fallback = None
    for m in DATE_RE.finditer(text or ""):
        got_month = MONTHS[m.group(1).lower().rstrip(".")]
        got_day = int(m.group(2))
        if got_month != month or got_day != day:
            continue
        phrase = re.sub(r"\s+", " ", m.group(0)).strip()
        if is_start_not_deadline(text or "", m.start(), m.end()):
            continue
        if _DEADLINE_CTX.search(_window_around(text or "", m.start(), m.end())):
            return phrase
        fallback = fallback or phrase
    return fallback


def _claim_doc_id(claim: dict) -> str | None:
    cit = claim.get("citation") or {}
    if cit.get("doc_id"):
        return cit["doc_id"]
    for c in claim.get("citations") or []:
        if c.get("doc_id"):
            return c["doc_id"]
    return None


def _add_phrase(phrases: list[str], seen: set[tuple[int, int]], phrase: str | None) -> None:
    if not phrase:
        return
    m = DATE_RE.search(phrase)
    if not m:
        return
    key = (MONTHS[m.group(1).lower().rstrip(".")], int(m.group(2)))
    if key in seen:
        return
    seen.add(key)
    phrases.append(phrase)


def _phrase_from_source(claims: list[dict], src: dict, fact: tuple) -> str | None:
    """Prefer a verified claim citing this source; else the retrieved source text."""
    doc_id = src.get("doc_id")
    for c in claims:
        if _claim_doc_id(c) != doc_id:
            continue
        blob = f"{c.get('text') or ''} {c.get('quote') or ''}"
        found = phrase_for_date_fact(blob, fact)
        if found:
            return found
    return phrase_for_date_fact(src.get("text") or "", fact)


def dates_from_conflict_records(
    claims: list[dict],
    conflict_pairs: list[dict] | None = None,
    chunks_by_id: dict | None = None,
) -> list[str]:
    """Date phrases from resolver contradiction records, never unrelated claim dates."""
    phrases: list[str] = []
    seen: set[tuple[int, int]] = set()
    pairs = [p for p in (conflict_pairs or []) if p.get("outcome") == "unresolved_contradiction"]
    by_id = chunks_by_id or {}
    if pairs and by_id:
        for p in pairs:
            a, b = by_id.get(p.get("a")), by_id.get(p.get("b"))
            if not a or not b:
                continue
            clash = p.get("clash") or []
            if clash:
                for fa, fb in clash:
                    if fa and fa[0] == "date":
                        _add_phrase(phrases, seen, _phrase_from_source(claims, a, fa))
                    if fb and fb[0] == "date":
                        _add_phrase(phrases, seen, _phrase_from_source(claims, b, fb))
            else:
                for src in (a, b):
                    related = [c for c in claims if _claim_doc_id(c) == src.get("doc_id")]
                    blob = " ".join(
                        f"{c.get('text') or ''} {c.get('quote') or ''}" for c in related
                    ) or (src.get("text") or "")
                    for phrase in date_mentions(blob):
                        loc = (blob or "").lower().find(phrase.lower()[: min(18, len(phrase))])
                        if loc >= 0 and is_start_not_deadline(blob, loc, loc + len(phrase)):
                            continue
                        _add_phrase(phrases, seen, phrase)
        return _sort_phrases(phrases)

    official = [c for c in claims if not c.get("alumni_experience")] or list(claims)
    mentions = date_mentions(*(f"{c.get('text') or ''} {c.get('quote') or ''}" for c in official))
    for phrase in mentions:
        _add_phrase(phrases, seen, phrase)
    return _sort_phrases(phrases)


def _sort_phrases(phrases: list[str]) -> list[str]:
    def key(p: str):
        m = DATE_RE.search(p)
        if not m:
            return (99, 99)
        return (MONTHS[m.group(1).lower().rstrip(".")], int(m.group(2)))

    return sorted(phrases, key=key)


def conflicting_date_phrases(claims: list[dict]) -> list[str]:
    """One display phrase per distinct calendar day from the given claims."""
    return dates_from_conflict_records(claims)


def conflict_lead_summary(
    claims: list[dict],
    conflict_pairs: list[dict] | None = None,
    chunks_by_id: dict | None = None,
) -> str:
    """Primary answer for unresolved official contradictions. Never picks a winner."""
    phrases = dates_from_conflict_records(claims, conflict_pairs, chunks_by_id)
    if len(phrases) >= 2:
        a, b = phrases[0], phrases[1]
        return (
            f"The official sources disagree: one says {a} and the other says {b}. "
            "Please confirm with AWS event support before relying on either date."
        )
    return (
        "The official sources disagree and neither overrides the other. "
        "Please confirm with AWS event support before relying on either value."
    )
