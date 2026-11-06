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
    assert "December 4" not in (a.get("summary") or "")


class _EmptyClaimsNova:
    name = "fake-nova-empty"

    def complete(self, system, user, **k):
        return json.dumps({"answer": "", "claims": []})


class _PrefixQuoteNova:
    """Reformatting + source-prefix; quote is not character-identical to the unit."""

    name = "fake-nova-prefix"

    def complete(self, system, user, **k):
        m = re.search(
            r"\[(P\d+\.U\d+)\] (Participants of the Program will receive the following benefits "
            r'\("Program Benefits"\):)',
            user,
        )
        assert m, "expected Program Benefits unit"
        return json.dumps(
            {
                "answer": "The grant covers a conference pass, roundtrip flight, and hotel.",
                "claims": [
                    {
                        "text": "The grant covers Program Benefits: a conference pass, roundtrip flight, and hotel.",
                        "source": m.group(1),
                        "quote": f"[P1.U3] Section 1.4 Participants of the Program will receive the following benefits (Program Benefits):",
                    }
                ],
            }
        )


class _Dec4NoiseNova:
    """Live-style: Nov. 13 claim plus Agenda December 4; FAQ November 14th omitted."""

    name = "fake-nova-dec4"

    def complete(self, system, user, **k):
        m13 = re.search(r"\[(P\d+\.U\d+)\](.*Nov\.?\s*13[\s\S]{0,80})", user)
        m_dec = re.search(r"\[(P\d+\.U\d+)\](.*December 4[\s\S]{0,40})", user)
        assert m13, "expected Nov. 13 unit"
        claims = [
            {
                "text": "The deadline for all requests is Nov. 13, 2026.",
                "source": m13.group(1),
                "quote": "The deadline for all requests is Nov. 13, 2026.",
            }
        ]
        if m_dec:
            claims.append(
                {
                    "text": "The event runs through Friday, December 4.",
                    "source": m_dec.group(1),
                    "quote": "Friday, December 4",
                }
            )
        return json.dumps({"answer": "The deadline for all requests is Nov. 13, 2026", "claims": claims})


def test_llm_empty_claims_still_answers_from_retrieved_terms(retriever, store):
    a = ask(
        BENEFITS_Q,
        PROFILE_GRANTEE_2026,
        retriever=retriever,
        store=store,
        generator=BedrockGenerator(client=_EmptyClaimsNova()),
    )
    assert a["refused"] is False
    assert a["claims"]
    blob = " ".join(c["text"] + " " + c["quote"] for c in a["claims"])
    assert re.search(r"conference pass", blob, re.I)
    assert a.get("generator_error")


def test_llm_source_prefix_and_stripped_quotes_are_kept(retriever, store):
    a = ask(
        BENEFITS_Q,
        PROFILE_GRANTEE_2026,
        retriever=retriever,
        store=store,
        generator=BedrockGenerator(client=_PrefixQuoteNova()),
    )
    assert a["claims"]
    assert any("Program Benefits" in (c.get("quote") or "") for c in a["claims"])


def test_conflict_lead_uses_faq_nov_14_not_agenda_december_4(retriever, store):
    a = ask(
        "When is the deadline to request accessibility accommodations for re:Invent 2026?",
        PROFILE_GRANTEE_2026,
        retriever=retriever,
        store=store,
        generator=BedrockGenerator(client=_Dec4NoiseNova()),
    )
    assert a["outcome_key"] == "unresolved_contradiction"
    lead = a.get("summary") or ""
    assert "disagree" in lead.lower()
    assert "13" in lead and "14" in lead
    assert "December" not in lead
    blob = " ".join(c["text"] + " " + c["quote"] for c in a["claims"])
    assert "14" in blob


class _NoLocalDoc:
    """Bedrock-shaped retriever: chunk text only, no full document body."""

    name = "bedrock-sim"

    def __init__(self, inner):
        self.inner = inner

    def retrieve(self, *a, **k):
        return self.inner.retrieve(*a, **k)

    def document_text(self, doc_id):
        return ""


class _RepairedNestedSourceNova:
    """Live F1 / cover_06: json_repair nested the claim into source; quote empty."""

    name = "fake-nova-repaired"

    def complete(self, system, user, **k):
        m = re.search(
            r"\[(P\d+\.U\d+)\] (Participants of the Program will receive the following benefits "
            r'\("Program Benefits"\):)',
            user,
        )
        assert m, "expected Program Benefits unit in retrieved passages"
        sid = m.group(1)

        def wrap(text, quote):
            return {
                "text": text,
                "source": str({"text": quote, "source": sid, "quote": quote}),
                "quote": "",
            }

        return json.dumps(
            {
                "answer": (
                    "The All Builders Welcome Grant covers a full conference pass, "
                    "roundtrip flight, and hotel accommodations."
                ),
                "claims": [
                    wrap(
                        "The grant covers a full conference pass to the event you applied for.",
                        'Participants of the Program will receive the following benefits ("Program Benefits"): - A full conference pass to the Event you applied for;',
                    ),
                    wrap(
                        "The grant covers roundtrip flight between an airport near (within 50 miles of) the address you list in your application and the city of the event.",
                        'Roundtrip flight between an airport near (within 50 miles of) the address you list in your application and the city of the Event ("Event Location");',
                    ),
                    wrap(
                        "The grant covers hotel accommodations in the event location during the event.",
                        "Hotel accommodations in Event Location during the Event.",
                    ),
                ],
            }
        )


def test_repaired_nested_source_claims_are_verified(retriever, store):
    a = ask(
        BENEFITS_Q,
        PROFILE_GRANTEE_2026,
        retriever=retriever,
        store=store,
        generator=BedrockGenerator(client=_RepairedNestedSourceNova()),
    )
    assert a["refused"] is False, a.get("dropped")
    assert a["claims"]
    assert not any((d.get("reason") or "") == "unknown source passage" for d in a.get("dropped") or [])
    blob = " ".join(c["text"] + " " + c["quote"] for c in a["claims"])
    assert re.search(r"conference pass", blob, re.I)
    assert re.search(r"flight", blob, re.I)
    assert re.search(r"hotel", blob, re.I)
    summary = a.get("summary") or ""
    assert re.search(r"conference pass", summary, re.I)
    assert "These AWS All Builders Welcome Grant Program Terms" not in summary


def test_extractive_grant_cover_uses_concise_source_grounded_summary(retriever, store):
    """cover_06: extractive fallback must not dump the Terms as the primary answer."""
    a = ask(
        "Please tell me: What does the All Builders Welcome Grant cover?",
        PROFILE_GRANTEE_2026,
        mode="extractive",
        retriever=retriever,
        store=store,
    )
    assert a["refused"] is False
    summary = a.get("summary") or ""
    assert summary
    assert re.search(r"conference pass", summary, re.I)
    assert re.search(r"flight", summary, re.I)
    assert re.search(r"hotel", summary, re.I)
    assert len(summary) < 800
    assert "These AWS All Builders Welcome Grant Program Terms" not in summary


def test_grant_coverage_verifies_when_local_document_text_is_empty(retriever, store):
    a = ask(
        BENEFITS_Q,
        PROFILE_GRANTEE_2026,
        retriever=_NoLocalDoc(retriever),
        store=store,
        generator=BedrockGenerator(client=_QuoteStyleNova()),
    )
    assert a["refused"] is False
    assert a["claims"]
    assert any("Program Benefits" in (c.get("quote") or "") for c in a["claims"])
