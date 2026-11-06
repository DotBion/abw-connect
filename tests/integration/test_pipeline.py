"""End-to-end pipeline tests against the local KB (no AWS)."""
import json
import re

from app.services.ask import ask
from app.services.chat import chat
from app.services.generator import BedrockGenerator
from app.services.store import MemoryStore


def test_citations_are_verified_against_source(retriever, store):
    a = ask(
        "What does the All Builders Welcome Grant cover?",
        {"event_year": 2026, "include_alumni": True, "role": "grantee"},
        mode="extractive",
        retriever=retriever,
        store=store,
    )
    assert a["claims"]
    for c in a["claims"]:
        assert c["citation"]["source_url"]
        assert c["quote"]
        page = retriever.document_text(c["citation"]["doc_id"])
        from app.services.verify import locate
        from app.services.textnorm import norm

        assert locate(norm(c["quote"]), page)


def test_new_chat_then_history_not_used_as_evidence(retriever, store):
    profile = {"event_year": 2026, "include_alumni": True, "role": "grantee"}
    a1 = chat("When and where is re:Invent 2026?", profile, mode="extractive", store=store, retriever=retriever)
    a2 = chat(
        "thanks!",
        profile,
        conversation_id=a1["conversation_id"],
        mode="extractive",
        store=store,
        retriever=retriever,
    )
    assert a2["kind"] == "greeting"
    hist = store.history(a1["conversation_id"])
    assert all(h["turn_type"] != "smalltalk" for h in hist)


def test_llm_timeout_falls_back_to_extractive(retriever, store):
    class Boom:
        name = "boom"

        def complete(self, *a, **k):
            raise TimeoutError("simulated timeout")

    from app.services.generator import BedrockGenerator

    gen = BedrockGenerator(client=Boom())
    a = ask(
        "When and where is re:Invent 2026?",
        {"event_year": 2026, "include_alumni": True, "role": "grantee"},
        retriever=retriever,
        store=store,
        generator=gen,
    )
    assert a["generator"] == "extractive"
    assert a["generator_error"]
    assert a["claims"]


PROFILE_GRANTEE_2026 = {"event_year": 2026, "include_alumni": True, "role": "grantee"}
BENEFITS_Q = "What does the All Builders Welcome Grant cover?"


class _QuoteStyleNova:
    """Replay the live AWS quote-style mismatch: single quotes around defined terms."""

    name = "fake-nova"
    swap_to = "Program Perks"

    def __init__(self, *, corrupt: bool = False):
        self.corrupt = corrupt

    def complete(self, system, user, **k):
        m = re.search(
            r"\[(P\d+\.U\d+)\] (Participants of the Program will receive the following benefits "
            r'\("Program Benefits"\):)',
            user,
        )
        assert m, "expected Program Benefits unit in retrieved passages"
        src, exact = m.group(1), m.group(2)
        quoted = exact.replace('"Program Benefits"', "'Program Benefits'")
        if self.corrupt:
            quoted = quoted.replace("Program Benefits", self.swap_to)
        return json.dumps(
            {
                "answer": "The grant covers a conference pass, roundtrip flight, and hotel.",
                "claims": [
                    {
                        "text": "The grant covers Program Benefits: a conference pass, roundtrip flight, and hotel.",
                        "source": src,
                        "quote": quoted,
                    }
                ],
            }
        )


def test_llm_single_quoted_program_benefits_claims_are_kept(retriever, store):
    a = ask(
        BENEFITS_Q,
        PROFILE_GRANTEE_2026,
        retriever=retriever,
        store=store,
        generator=BedrockGenerator(client=_QuoteStyleNova()),
    )
    assert a["kind"] == "answer"
    assert a["refused"] is False
    assert a["claims"], a.get("dropped")
    assert any("Program Benefits" in (c.get("quote") or "") for c in a["claims"])
    assert not any("substring" in (d.get("reason") or "") for d in a.get("dropped") or [])


def test_llm_altered_program_benefits_wording_is_still_dropped(retriever, store):
    a = ask(
        BENEFITS_Q,
        PROFILE_GRANTEE_2026,
        retriever=retriever,
        store=store,
        generator=BedrockGenerator(client=_QuoteStyleNova(corrupt=True)),
    )
    assert not any(_QuoteStyleNova.swap_to in (c.get("quote") or "") for c in a["claims"])
    dropped = a.get("dropped") or []
    assert dropped
    assert any("substring" in (d.get("reason") or "") for d in dropped)


class _OneSidedDeadlineNova:
    """Replay live AWS: Nova names Nov. 13 as *the* deadline while both dates are in passages."""

    name = "fake-nova-deadline"

    def complete(self, system, user, **k):
        m13 = re.search(
            r"\[(P\d+\.U\d+)\](.*Nov\.?\s*13[\s\S]{0,80})",
            user,
        )
        m14 = re.search(
            r"\[(P\d+\.U\d+)\](.*November 14th[\s\S]{0,80})",
            user,
        )
        assert m13 and m14, "expected both Nov. 13 and November 14th units in passages"
        q13 = "The deadline for all requests is Nov. 13, 2026."
        q14 = "all requests must be received by November 14th."
        return json.dumps(
            {
                "answer": "The deadline for all requests is Nov. 13, 2026",
                "claims": [
                    {
                        "text": "The deadline for all requests is Nov. 13, 2026.",
                        "source": m13.group(1),
                        "quote": q13,
                    },
                    {
                        "text": "All requests must be received by November 14th.",
                        "source": m14.group(1),
                        "quote": q14,
                    },
                ],
            }
        )


def test_llm_onesided_deadline_summary_is_replaced_with_both_dates(retriever, store):
    a = ask(
        "When is the deadline to request accessibility accommodations?",
        PROFILE_GRANTEE_2026,
        retriever=retriever,
        store=store,
        generator=BedrockGenerator(client=_OneSidedDeadlineNova()),
    )
    assert a["outcome_key"] == "unresolved_contradiction"
    lead = a.get("summary") or ""
    assert "disagree" in lead.lower()
    assert "13" in lead and "14" in lead
    assert not lead.lower().lstrip().startswith("the deadline for all requests is")
    assert any(n.get("kind") == "unresolved_contradiction" for n in a.get("notes") or [])
    blob = " ".join(c["text"] + " " + c["quote"] for c in a["claims"])
    assert "13" in blob and "14" in blob
