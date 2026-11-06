"""Ask workflow: retrieval -> support -> resolver -> generate -> verify -> answer.

History is never evidence. Alumni experience never overrides official guidance.
"""
from __future__ import annotations

import re
import time
from typing import Any

from ..config import MIN_SCORE, OFF_TOPIC_SCORE, DEFAULT_EVENT_YEAR
from . import smalltalk
from .generator import (
    _overlap,
    bind_claim_source,
    get_generator,
    normalize_generated_claim,
    source_passage_id,
    unit_texts,
)
from .resolver import facts, resolve, slot_of
from .retrieval import Retriever, get_retriever
from .store import Store, get_store
from .textnorm import tokenize, topic_of
from .index import EXPAND, STOP as INDEX_STOP

_STOP = {
    "the", "a", "an", "is", "are", "was", "be", "to", "of", "in", "on", "at", "for", "and",
    "or", "my", "me", "i", "we", "you", "do", "does", "what", "when", "where", "who", "how",
    "which", "why", "with", "from", "this", "that", "it", "can", "need",
}
_DOMAIN_STOP = {
    "abw", "grant", "aws", "reinvent", "event", "policy", "official", "question", "please",
    "re", "invent", "all", "builders", "welcome", "conference", "page", "document",
}
from .present import conflict_lead_summary, llm_answer_is_dump, phrase_for_date_fact
from .verify import (
    _focus_tokens,
    _looks_structured_list,
    align_quote,
    clip_quote_to_support,
    expand_list_span,
    expand_to_containing_line,
    locate,
    omitted_claim_texts,
    summary_covers_question,
    verify,
    verify_summary,
)

OUTCOME_LABEL = {
    "compatible": "Compatible",
    "explicit_exception": "Explicit exception",
    "superseded": "Superseded",
    "unresolved_contradiction": "Unresolved contradiction",
    "official_over_alumni": "Compatible",
}


def _lexical_support(question: str, hits) -> bool:
    """Require distinctive query tokens to appear in the top passages.

    Raw BM25 scores are not comparable across queries, so a numeric floor alone
    would treat off-topic questions as supported.
    """
    qtoks = [t for t in tokenize(question) if t not in _STOP and t not in INDEX_STOP]
    if not qtoks or not hits:
        return False

    def _text(h) -> str:
        if isinstance(h, dict):
            return h.get("text") or ""
        return getattr(h, "text", "") or ""

    blob = " ".join(_text(h) for h in hits[:8])
    found = set(tokenize(blob))

    def present(tok: str) -> bool:
        if tok in found:
            return True
        return any(e in found for e in EXPAND.get(tok, []))

    distinctive = [t for t in qtoks if t not in _DOMAIN_STOP]
    if distinctive:
        hit = sum(1 for t in distinctive if present(t))
        return hit / len(distinctive) >= 0.34
    return sum(1 for t in qtoks if present(t)) / len(qtoks) >= 0.5


def _cite(c: dict, span=None, quote=None) -> dict:
    return dict(
        doc_id=c.get("doc_id"),
        title=c.get("title"),
        section=c.get("section"),
        source_url=c.get("source_url"),
        event_year=c.get("event_year"),
        source_type=c.get("source_type"),
        retrieval_date=c.get("retrieval_date"),
        evidence_span=list(span) if span else None,
        alumni_experience=c.get("source_type") == "alumni_experience",
    )


def select_chunks(question: str, hits: list[dict]) -> tuple[str | None, list[dict]]:
    """Pick answer passages from the top hits, preferring official docs, and always
    keeping other-document passages so the resolver can see disagreements."""
    if not hits:
        return None, []
    qt = topic_of(question) or hits[0].get("topic")

    def sort_key(h):
        official = 1.0 if h.get("source_type") == "official" else 0.85
        return (h.get("score") or 0) * official

    ranked = sorted(hits, key=sort_key, reverse=True)
    chosen: list[dict] = []
    seen_ids: set[str] = set()
    seen_docs: set[str] = set()
    for h in ranked:
        if h["id"] in seen_ids:
            continue
        if h["doc_id"] in seen_docs and h.get("source_type") != "official":
            continue
        chosen.append(h)
        seen_ids.add(h["id"])
        seen_docs.add(h["doc_id"])
        if len(chosen) >= 6:
            break
    if not chosen:
        chosen = [ranked[0]]
    # Official first-passages are primary for extractive quoting.
    official = [c for c in chosen if c.get("source_type") == "official"]
    primary_ids = {c["id"] for c in (official[:3] or chosen[:2])}
    for h in chosen:
        h["primary"] = h["id"] in primary_ids
    return qt, chosen


def _answerable(retriever: Retriever, event_year: int, include_alumni: bool):
    def ok(q: str) -> bool:
        hits = retriever.retrieve(q, event_year=event_year, include_alumni=include_alumni, k=8)
        if not hits:
            return False
        return (hits[0].score or 0) >= MIN_SCORE
    return ok


def _topics(question, topic_hint=None, hits=()):
    out = [topic_of(question), topic_hint] + [getattr(h, "topic", None) or (h.get("topic") if isinstance(h, dict) else None) for h in list(hits)[:3]]
    return [t for i, t in enumerate(out) if t and t not in out[:i]]


def _friendly_refusal(out, reason, question, retriever, event_year, include_alumni, topic_hint=None, hits=()):
    msg, sugg = smalltalk.refusal_reply(
        reason,
        _topics(question, topic_hint, hits),
        _answerable(retriever, event_year, include_alumni),
        question=question,
    )
    out.update(refusal_reason=reason, message=msg, suggestions=sugg)
    return out


def evidence_page(chunk: dict, active: list[dict] | None, retriever) -> str:
    """Text the verifier may search.

    On AWS, Bedrock Retrieve returns per-chunk text and document_text() is often
    empty (no local copy of the doc). Never verify against only the first chunk
    of a doc_id: union the local doc (if any) with every retrieved sibling chunk.
    """
    doc_id = chunk.get("doc_id")
    parts: list[str] = []
    seen: set[str] = set()

    def add(text: str | None) -> None:
        t = (text or "").strip()
        if t and t not in seen:
            seen.add(t)
            parts.append(t)

    if retriever is not None and doc_id:
        try:
            add(retriever.document_text(doc_id))
        except Exception:
            pass
    add(chunk.get("title"))
    add(chunk.get("section"))
    year = chunk.get("event_year")
    if year:
        add(str(year))
    add(chunk.get("text"))
    for other in active or []:
        if other.get("doc_id") == doc_id:
            add(other.get("text"))
    return "\n\n".join(parts)


def _passage_index(source: str | None, n: int) -> int | None:
    sid = source_passage_id(source)
    if not sid:
        return None
    try:
        pi = int(sid.split(".")[0].lstrip("Pp")) - 1
    except (TypeError, ValueError):
        return None
    if 0 <= pi < n:
        return pi
    return None


def _resolve_chunk(cl: dict, active: list[dict]):
    """Map a claim to a retrieved passage, recovering nested/malformed source ids."""
    if not active:
        return None, None
    pi = _passage_index(cl.get("source"), len(active))
    if pi is not None:
        return pi, active[pi]
    quote = cl.get("quote") or cl.get("text") or ""
    if not quote:
        return None, None
    for i, chunk in enumerate(active):
        page = chunk.get("text") or ""
        snapped, _span = align_quote(quote, page)
        if snapped:
            return i, chunk
    return None, None


def _timeout_error(gen_error: str | None) -> bool:
    s = (gen_error or "").lower()
    return "timeout" in s


def _hit_text(h) -> str:
    if isinstance(h, dict):
        return h.get("text") or ""
    return getattr(h, "text", "") or ""


def _hit_id(h) -> str:
    if isinstance(h, dict):
        return str(h.get("id") or "")
    return str(getattr(h, "id", "") or "")


def _expand_query(question: str) -> str:
    extra: list[str] = []
    seen = set(tokenize(question or ""))
    for t in tokenize(question or ""):
        for e in EXPAND.get(t, []):
            if e not in seen and e not in _SALVAGE_BRAND:
                seen.add(e)
                extra.append(e)
    if not extra:
        return ""
    return f"{question} {' '.join(extra[:12])}"


def _top_up_hits(retriever, question: str, hits, event_year: int, include_alumni: bool):
    """One extra retrieve when expanded question facts or a second deadline date are missing."""
    if retriever is None:
        return hits
    blob = " ".join(_hit_text(h) for h in (hits or [])[:8])
    found = set(tokenize(blob))
    extra_toks = set()
    for t in tokenize(question or ""):
        extra_toks.update(EXPAND.get(t, []))
    extra_toks -= _SALVAGE_BRAND | _STOP | INDEX_STOP
    missing_expand = bool(extra_toks) and not (extra_toks & found)
    date_gap = False
    if slot_of(question or "") == "accessibility_request_deadline":
        days = {
            (f[1], f[2])
            for h in hits or []
            for f in facts(_hit_text(h))
            if f and f[0] == "date"
        }
        date_gap = len(days) < 2
    if not missing_expand and not date_gap:
        return hits
    q2 = _expand_query(question)
    if date_gap:
        q2 = (q2 or question) + " received by November"
    if not q2 or q2.strip() == (question or "").strip():
        return hits
    try:
        more = retriever.retrieve(
            q2, event_year=event_year, include_alumni=include_alumni, k=8
        )
    except Exception:
        return hits
    seen = {_hit_id(h) for h in hits or []}
    out = list(hits or [])
    for h in more or []:
        hid = _hit_id(h)
        if hid and hid not in seen:
            seen.add(hid)
            out.append(h)
    return out


def _sibling_list_claims(question: str, claims: list, active: list, retriever) -> list[dict]:
    """Bind other list items in an already-verified span (pass bullet → flight/hotel, B → A)."""
    if not claims or not active:
        return []
    # Same-fact synonyms (airfare/flight), not retrieval EXPAND (pay→hotel).
    focus = _focus_tokens(question or "")
    if not focus:
        for t in tokenize(question or ""):
            if t in _STOP:
                continue
            focus.update(EXPAND.get(t, []))
            if t not in _SALVAGE_BRAND:
                focus.add(t)
        focus -= _SALVAGE_BRAND
    have = {(c.get("quote") or "").strip() for c in claims}
    have.update((c.get("text") or "").strip() for c in claims)
    extra: list[dict] = []
    for cl in claims:
        pi, chunk = None, None
        doc = (cl.get("citation") or {}).get("doc_id")
        if doc:
            for i, c in enumerate(active):
                if c.get("doc_id") == doc:
                    pi, chunk = i, c
                    break
        if chunk is None:
            pi, chunk = _resolve_chunk(
                {"quote": cl.get("quote") or "", "text": cl.get("text") or "", "source": ""},
                active,
            )
        if chunk is None:
            continue
        page = evidence_page(chunk, active, retriever)
        loc = locate(cl.get("quote") or "", page)
        snapped = ""
        if loc:
            s, e = expand_list_span(page, loc, bullets=True)
            snapped = page[s:e]
        if not snapped or not _looks_structured_list(snapped):
            snapped, _span = align_quote(cl.get("quote") or "", page)
        if not snapped or not _looks_structured_list(snapped):
            continue
        src = f"P{pi + 1}.U0" if pi is not None else None
        for line in snapped.splitlines():
            line = line.strip().rstrip(";")
            if len(line) < 24 or len(line) > 400:
                continue
            if line in have or any(h and (h in line or line in h) for h in have):
                continue
            if re.search(r"#{2,}", line) or llm_answer_is_dump(line):
                continue
            if line.endswith(":") and len(line) < 120:
                continue
            utoks = set(tokenize(line))
            if not (focus & utoks):
                continue
            extra.append(dict(text=line, source=src, quote=line, added_by="list_sibling"))
            have.add(line)
            if len(extra) >= 6:
                return extra
    return extra


_SALVAGE_BRAND = {
    "grant", "abw", "aws", "all", "builders", "welcome", "program", "reinvent", "event",
}
# Salvage ranking only. "conference" stays FACTISH for entailment (conference pass)
# but must not hide travel-buffer units that never say "conference".
_SALVAGE_FACTS = {
    "hotel", "lodging", "flight", "roundtrip", "airfare", "student", "students",
    "suite", "pass", "deadline", "eligible", "university",
}


def _short_evidence_claims(question: str, chunks: list[dict]) -> list[dict]:
    """Last resort: short retrieved units that overlap the question.

    Used only when the LLM produced no verified claim. Units stay sentence/bullet
    sized so Terms dumps never become the answer. Score expanded question facts
    (pass/flight/hotel, student, deadline) above brand-name overlap so marketing
    paragraphs do not beat the supporting bullets.
    """
    qtoks = [t for t in tokenize(question) if t not in _STOP]
    focus: set[str] = set()
    for t in qtoks:
        focus.update(EXPAND.get(t, []))
        if t not in _SALVAGE_BRAND:
            focus.add(t)
    focus -= _SALVAGE_BRAND
    scored: list[tuple[float, int, int, str]] = []
    for pi, c in enumerate(chunks or []):
        if c.get("source_type") != "official":
            continue
        for ui, t in unit_texts(c):
            if len(t) < 24 or len(t) > 400:
                continue
            if re.search(r"#{2,}", t) or llm_answer_is_dump(t):
                continue
            n = _overlap(question, t)
            if n <= 0:
                continue
            utoks = set(tokenize(t))
            n_focus = len(focus & utoks)
            if n_focus <= 0:
                continue
            n_fact = len((focus & _SALVAGE_FACTS) & utoks)
            score = (n_focus * 8 + n_fact * 4 + n) / max(len(t) / 100.0, 1.0)
            scored.append((score, n_fact, pi, ui, t))
    scored.sort(key=lambda row: -row[0])
    out = []
    for _n, _nf, pi, ui, t in scored[:4]:
        out.append(dict(text=t, source=f"P{pi + 1}.U{ui}", quote=t, added_by="short_unit"))
    return out


def _room_type_unspecified(question: str, claims: list) -> bool:
    """True when the user asked about room type/suite and no claim actually says so."""
    q = (question or "").lower()
    if not any(k in q for k in ("suite", "room type", "own room", "upgrade")):
        return False
    blob = " ".join((c.get("text") or "") + " " + (c.get("quote") or "") for c in claims or []).lower()
    return not any(k in blob for k in ("suite", "room type", "own room"))


def _collect_verified(raw, active, retriever, question: str | None = None):
    pages: dict[str, str] = {}
    claims, dropped = [], []
    for original in raw:
        cl = normalize_generated_claim(original) if isinstance(original, dict) else {}
        _pi, c = _resolve_chunk(cl, active)
        if c is None:
            dropped.append(dict(original if isinstance(original, dict) else cl, reason="unknown source passage"))
            continue
        key = c["doc_id"]
        if key not in pages:
            pages[key] = evidence_page(c, active, retriever)
        page = pages[key]
        quote = cl.get("quote") or ""
        text = cl.get("text") or ""
        ok, why, span = verify(text, quote, page, question=question)
        if ok:
            aligned = page[span[0] : span[1]] if span else quote
            published = clip_quote_to_support(text, aligned)
            loc = locate(published, page)
            if loc:
                published = page[loc[0] : loc[1]]
                span = loc
            dumpish = bool(re.search(r"#{2,}", text)) or (
                len(text) > 600 and text[:80].strip() == (quote or aligned)[:80].strip()
            )
            citation = _cite(c, span)
            claims.append(
                dict(
                    text=published if dumpish else text,
                    quote=published,
                    citation=citation,
                    citations=[citation],
                    role="answer",
                    alumni_experience=c.get("source_type") == "alumni_experience",
                )
            )
        else:
            dropped.append(dict(cl, reason=why))
    return claims, dropped


def _accept_rewrite(cand: str | None, question: str, claims: list, dropped: list) -> tuple[str | None, list[str]]:
    """Return (accepted summary, omitted-fact notes). Invention fails drop the candidate."""
    if not cand:
        return None, []
    if llm_answer_is_dump(cand):
        dropped.append(dict(text=cand[:400], source="answer", quote="", reason="answer copied retrieved passages"))
        return None, []
    ok, why = verify_summary(
        cand,
        [cl["quote"] for cl in claims],
        [cl["text"] for cl in claims],
        question=question,
    )
    if not ok:
        dropped.append(dict(text=cand, source="answer", quote="", reason=why))
        return None, []
    okc, whyc = summary_covers_question(question, cand, claims)
    if not okc:
        dropped.append(dict(text=cand, source="answer", quote="", reason=whyc))
        return None, omitted_claim_texts(question, cand, claims)
    return cand, []


def _rewrite_from_verified_claims(gen, question: str, claims: list, dropped: list, gen_error) -> str | None:
    """Bounded LLM rewrite from the question plus verified claim text and quotes."""
    writer = getattr(gen, "short_answer", None)
    if not callable(writer) or _timeout_error(gen_error):
        return None
    last_ok = None
    omitted = None
    for _ in (1, 2):
        try:
            cand = writer(question, claims, omitted=omitted)
        except Exception as e:
            dropped.append(
                dict(text="", source="answer", quote="", reason=f"short_answer: {type(e).__name__}: {str(e)[:160]}")
            )
            return last_ok
        accepted, omitted = _accept_rewrite(cand, question, claims, dropped)
        if accepted:
            return accepted
        if omitted:
            # Completeness miss, not invention: keep as last resort so claims_exist is not blank.
            last_ok = cand
            continue
        break
    return last_ok


def _log_unanswered(store: Store, question: str, reason: str, event_year: int, conversation_id=None):
    try:
        store.add_unanswered(
            dict(
                question=question,
                reason=reason,
                event_year=event_year,
                conversation_id=conversation_id,
                source="system_refusal",
            )
        )
    except Exception:
        pass


def ask(
    question: str,
    profile: dict | None = None,
    mode: str | None = None,
    *,
    retriever: Retriever | None = None,
    store: Store | None = None,
    generator=None,
    history=None,
    llm_budget_s=None,
    topic_hint=None,
    conversation_id=None,
) -> dict[str, Any]:
    t0 = time.time()
    profile = dict(profile or {})
    profile.setdefault("event_year", DEFAULT_EVENT_YEAR)
    profile.setdefault("include_alumni", True)
    profile.setdefault("role", "grantee")
    event_year = int(profile["event_year"])
    include_alumni = bool(profile.get("include_alumni", True))
    retriever = retriever or get_retriever()
    store = store or get_store()

    base = dict(
        question=question,
        profile=profile,
        claims=[],
        dropped=[],
        notes=[],
        summary=None,
        kind="answer",
        retrieval=retriever.name,
    )
    kind = smalltalk.classify(question)
    if kind == "greeting":
        msg, sugg = smalltalk.reply("greeting")
        return dict(
            base,
            kind="greeting",
            refused=False,
            refusal=None,
            outcome=None,
            generator=None,
            message=msg,
            suggestions=sugg,
            latency_ms=int((time.time() - t0) * 1000),
        )
    if kind == "task_request":
        msg, sugg = smalltalk.task_reply(
            question,
            _topics(question, topic_hint),
            _answerable(retriever, event_year, include_alumni),
        )
        return dict(
            base,
            kind="task_request",
            refused=True,
            refusal_reason="task_request",
            refusal="Task request: the assistant answers questions, it does not send email or fill forms.",
            outcome=None,
            generator=None,
            message=msg,
            suggestions=sugg,
            latency_ms=int((time.time() - t0) * 1000),
        )

    hits_p = retriever.retrieve(question, event_year=event_year, include_alumni=include_alumni, k=16)
    hits_p = _top_up_hits(retriever, question, hits_p, event_year, include_alumni)
    hits = [p.as_dict() if hasattr(p, "as_dict") else dict(p) for p in hits_p]
    best = hits_p[0].score if hits_p else 0.0
    supported = bool(hits_p) and best >= MIN_SCORE and _lexical_support(question, hits_p)

    if kind == "maybe_off_topic" and (not supported or best < OFF_TOPIC_SCORE):
        msg, sugg = smalltalk.reply("off_topic")
        return dict(
            base,
            kind="off_topic",
            refused=False,
            refusal=None,
            outcome=None,
            generator=None,
            message=msg,
            suggestions=sugg,
            latency_ms=int((time.time() - t0) * 1000),
        )
    if not supported:
        out = dict(
            base,
            refused=True,
            outcome=None,
            generator=None,
            refusal="I couldn't find this in the documents that apply to you.",
        )
        _friendly_refusal(out, "no_support", question, retriever, event_year, include_alumni, topic_hint, hits_p)
        _log_unanswered(store, question, "no_support", event_year, conversation_id)
        out["latency_ms"] = int((time.time() - t0) * 1000)
        return out

    topic, chunks = select_chunks(question, [dict(h) for h in hits])
    res = resolve(chunks, topic, question=question)
    active = [c for c in chunks if c["id"] not in res["suppressed"]]
    # Official text that was suppressed only because of alumni never stays suppressed that way
    # (resolve already drops alumni). Keep official active always unless superseded.

    gen = generator or get_generator(mode)
    if llm_budget_s is not None and hasattr(gen, "budget_s"):
        gen.budget_s = llm_budget_s
    gen_error = None
    try:
        raw = gen.claims(question, profile, active, history=history) if history else gen.claims(question, profile, active)
    except Exception as e:
        gen_error = f"{type(e).__name__}: {str(e)[:300]}"
        raw = []

    raw = [bind_claim_source(cl, active) for cl in raw if isinstance(cl, dict)]

    if res["outcome"] == "unresolved_contradiction":
        cited = { (source_passage_id(cl.get("source")) or "").split(".")[0] for cl in raw if cl.get("source") }
        conflict_ids = {
            x
            for p in res["pairs"]
            if p["outcome"] == "unresolved_contradiction"
            for x in (p["a"], p["b"])
        }
        needed_by_id: dict[str, list] = {}
        for p in res["pairs"]:
            if p.get("outcome") != "unresolved_contradiction":
                continue
            for fa, fb in p.get("clash") or []:
                if fa and fa[0] == "date":
                    needed_by_id.setdefault(p["a"], []).append(fa)
                if fb and fb[0] == "date":
                    needed_by_id.setdefault(p["b"], []).append(fb)
        for pi, c in enumerate(active):
            if c["id"] not in conflict_ids:
                continue
            uncited = f"P{pi + 1}" not in cited
            needed = needed_by_id.get(c["id"]) or []
            prefix = f"P{pi + 1}."
            for ui, t in unit_texts(c):
                want = (uncited and facts(t)) or any(phrase_for_date_fact(t, f) for f in needed)
                if not want:
                    continue
                already = any(
                    (cl.get("quote") or "") == t and str(cl.get("source") or "").startswith(prefix)
                    for cl in raw
                )
                if already:
                    continue
                date_targets = needed or [f for f in facts(t) if f and f[0] == "date"]
                snippet = t
                date_hit = ""
                for fact in date_targets:
                    hit = phrase_for_date_fact(t, fact)
                    if not hit:
                        continue
                    date_hit = hit
                    loc = t.lower().find(hit.lower())
                    if loc >= 0:
                        span = expand_to_containing_line(t, (loc, loc + len(hit)))
                        snippet = (t[span[0] : span[1]] or "").strip()
                    else:
                        snippet = clip_quote_to_support(hit, t)
                    if hit.lower() not in snippet.lower():
                        snippet = clip_quote_to_support(hit, t)
                    break
                else:
                    snippet = clip_quote_to_support(t[:200], t)
                if len(snippet) > 600:
                    snippet = clip_quote_to_support(date_hit or snippet[:200], snippet)
                raw.append(
                    dict(
                        text=snippet,
                        source=f"P{pi + 1}.U{ui}",
                        quote=snippet,
                        added_by="resolver",
                    )
                )

    claims, dropped = _collect_verified(raw, active, retriever, question=question)
    llm_had_claims = bool(claims)
    if not claims and not _timeout_error(gen_error):
        salvage = _short_evidence_claims(question, active)
        extra, extra_dropped = _collect_verified(salvage, active, retriever, question=question)
        dropped.extend(extra_dropped)
        if extra:
            dropped.append(
                dict(
                    text="",
                    source="salvage",
                    quote="",
                    reason="llm claims empty; bound short retrieved units",
                )
            )
            claims = extra

    siblings = _sibling_list_claims(question, claims, active, retriever)
    if siblings:
        more, more_dropped = _collect_verified(siblings, active, retriever, question=question)
        dropped.extend(more_dropped)
        seen_q = {(c.get("quote") or "").strip() for c in claims}
        for c in more:
            q = (c.get("quote") or "").strip()
            if q and q not in seen_q:
                claims.append(c)
                seen_q.add(q)

    # A sentence whose LLM claims all died must not be kept and re-checked
    # against unrelated salvage quotes (live student false-yes / suite negative).
    summary = getattr(gen, "summary", None) if (gen_error is None and llm_had_claims) else None
    if res["outcome"] == "unresolved_contradiction" and claims:
        # Never publish a one-sided LLM summary when official sources conflict.
        if summary:
            dropped.append(
                dict(text=summary, source="answer", quote="", reason="replaced: unresolved contradiction")
            )
        summary = conflict_lead_summary(
            claims,
            [p for p in res["pairs"] if p.get("outcome") == "unresolved_contradiction"],
            {c["id"]: c for c in chunks},
        )
    elif res["outcome"] != "unresolved_contradiction":
        if summary:
            if llm_answer_is_dump(summary):
                dropped.append(
                    dict(text=summary[:400], source="answer", quote="", reason="answer copied retrieved passages")
                )
                summary = None
            else:
                ok, why = verify_summary(
                    summary,
                    [cl["quote"] for cl in claims],
                    [cl["text"] for cl in claims],
                    question=question,
                )
                if not ok:
                    dropped.append(dict(text=summary, source="answer", quote="", reason=why))
                    summary = None
                else:
                    okc, whyc = summary_covers_question(question, summary, claims)
                    if not okc:
                        dropped.append(dict(text=summary, source="answer", quote="", reason=whyc))
                        summary = None
        if not summary and claims:
            summary = _rewrite_from_verified_claims(gen, question, claims, dropped, gen_error)

    notes = []
    by_id = {c["id"]: c for c in chunks}
    for p in res["pairs"]:
        if p["outcome"] == "unresolved_contradiction":
            a, b = by_id[p["a"]], by_id[p["b"]]
            notes.append(
                dict(
                    kind="unresolved_contradiction",
                    text=(
                        "These two official sources disagree and neither states that it overrides the other: "
                        f"'{a['title']}' ({a.get('section')}) and '{b['title']}' ({b.get('section')}). "
                        "Both cited values are shown; please confirm with AWS event support "
                        "(awsreinvent-support@amazon.com) before relying on a deadline."
                    ),
                    citations=[_cite(a), _cite(b)],
                )
            )
        elif p["outcome"] in ("explicit_exception", "superseded"):
            w, l = by_id[p["winner"]], by_id[p["loser"]]
            notes.append(
                dict(
                    kind=p["outcome"],
                    text=f"'{w['title']}' governs here over '{l['title']}'.",
                    citations=[_cite(w)],
                )
            )
        elif p["outcome"] == "official_over_alumni":
            w, l = by_id[p["winner"]], by_id[p["loser"]]
            notes.append(
                dict(
                    kind="official_over_alumni",
                    text=(
                        f"Official guidance from '{w['title']}' is shown. "
                        f"'{l['title']}' is personal alumni experience and does not override official guidance."
                    ),
                    citations=[_cite(w), _cite(l)],
                )
            )

    # One callout per conflict pair-set is enough for the UI.
    uniq_notes, seen_notes = [], set()
    for n in notes:
        key = (n["kind"], tuple(sorted((c.get("doc_id") or "") for c in n.get("citations") or [])))
        if key in seen_notes:
            continue
        seen_notes.add(key)
        uniq_notes.append(n)
    notes = uniq_notes

    if any(c.get("source_type") == "alumni_experience" for c in active):
        if not any(n["kind"] == "alumni_experience" for n in notes):
            notes.append(
                dict(
                    kind="alumni_experience",
                    text="Some cited passages are personal alumni experience, not official AWS guidance. They are labeled in the citations.",
                    citations=[
                        _cite(c)
                        for c in active
                        if c.get("source_type") == "alumni_experience"
                    ],
                )
            )

    unspecified = _room_type_unspecified(question, claims)
    if unspecified:
        if summary:
            dropped.append(
                dict(text=summary, source="answer", quote="", reason="docs do not specify room type")
            )
        summary = None
    refused = not claims or unspecified
    out = dict(
        base,
        claims=claims,
        dropped=dropped,
        notes=notes,
        refused=refused,
        refusal="No claim survived verification, so I won't answer." if refused else None,
        outcome=OUTCOME_LABEL.get(res["outcome"], res["outcome"]),
        outcome_key=res["outcome"],
        topic=topic,
        generator=gen.name,
        generator_error=gen_error,
        summary=summary,
        llm_attempts=getattr(gen, "attempts", None),
        passages=[
            dict(
                id=c["id"],
                title=c["title"],
                section=c["section"],
                source_type=c.get("source_type"),
                event_year=c.get("event_year"),
                suppressed=c["id"] in res["suppressed"],
                score=round(float(c.get("score") or 0), 4),
                primary=bool(c.get("primary")),
            )
            for c in chunks
        ],
        latency_ms=int((time.time() - t0) * 1000),
    )
    if refused:
        why = "unspecified" if unspecified else "no_verified_claim"
        _friendly_refusal(out, why, question, retriever, event_year, include_alumni, topic_hint, chunks)
        _log_unanswered(store, question, why, event_year, conversation_id)
        out["latency_ms"] = int((time.time() - t0) * 1000)
    return out
