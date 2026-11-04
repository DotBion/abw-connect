"""End-to-end pipeline tests against the local KB (no AWS)."""
from app.services.ask import ask
from app.services.chat import chat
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
