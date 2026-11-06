"""Display-side helpers. Never invent facts; only rearrange verified claims/notes."""
from __future__ import annotations

import re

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


def conflicting_date_phrases(claims: list[dict]) -> list[str]:
    """One display phrase per distinct day-of-month, sorted by day (not score)."""
    official = [c for c in claims if not c.get("alumni_experience")] or list(claims)
    mentions = date_mentions(*(f"{c.get('text') or ''} {c.get('quote') or ''}" for c in official))
    by_day: dict[int, str] = {}
    for phrase in mentions:
        day = _day_number(phrase)
        if day is None or day in by_day:
            continue
        by_day[day] = phrase
    return [by_day[d] for d in sorted(by_day)]


def conflict_lead_summary(claims: list[dict]) -> str:
    """Primary answer for unresolved official contradictions. Never picks a winner."""
    phrases = conflicting_date_phrases(claims)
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
