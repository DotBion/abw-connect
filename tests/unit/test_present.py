from app.services.present import conflict_lead_summary, conflicting_date_phrases, coverage_lead


C13 = dict(
    text="The deadline for all requests is Nov. 13, 2026.",
    quote="The deadline for all requests is Nov. 13, 2026.",
    alumni_experience=False,
    citation={"doc_id": "official/2026/accessibility-services"},
)
C14 = dict(
    text="All requests must be received by November 14th.",
    quote="all requests must be received by November 14th.",
    alumni_experience=False,
    citation={"doc_id": "official/2026/faqs-accessibility"},
)
DEC4 = dict(
    text="The event runs through Friday, December 4.",
    quote="Friday, December 4",
    alumni_experience=False,
    citation={"doc_id": "official/2026/agenda"},
)

A11Y_SRC = dict(
    id="page-a11y",
    doc_id="official/2026/accessibility-services",
    title="Accessibility services at re:Invent 2026",
    section="How to request a service",
    text=(
        "The following services are only available by advance request. "
        "The deadline for all requests is Nov. 13, 2026. "
        "Requests received after this date cannot be guaranteed."
    ),
)
FAQ_SRC = dict(
    id="faq-a11y",
    doc_id="official/2026/faqs-accessibility",
    title="re:Invent 2026 FAQs — Accessibility services",
    section="What accessibility services will be available at re:Invent?",
    text=(
        "To properly coordinate services, all requests must be received by November 14th. "
        "Requests for services received after this date cannot be guaranteed."
    ),
)
AGENDA_SRC = dict(
    id="agenda",
    doc_id="official/2026/agenda",
    title="re:Invent 2026 Agenda",
    section="Agenda",
    text="Friday, December 4",
)

PAIRS = [
    dict(
        outcome="unresolved_contradiction",
        a="page-a11y",
        b="faq-a11y",
        clash=[(("date", 11, 13, 2026), ("date", 11, 14, None))],
    )
]
BY_ID = {A11Y_SRC["id"]: A11Y_SRC, FAQ_SRC["id"]: FAQ_SRC, AGENDA_SRC["id"]: AGENDA_SRC}


def test_conflict_lead_includes_both_dates_and_disagreement():
    lead = conflict_lead_summary([C13, C14])
    assert "disagree" in lead.lower()
    assert "13" in lead and "14" in lead
    assert "confirm" in lead.lower()
    assert not lead.lower().startswith("the deadline for all requests is")


def test_conflict_lead_order_is_by_day_not_claim_order():
    """Higher-scoring / first-listed chunk must not pick the winner or the lead order."""
    lead_high_14_first = conflict_lead_summary([C14, C13])
    lead_high_13_first = conflict_lead_summary([C13, C14])
    assert lead_high_14_first == lead_high_13_first
    assert lead_high_13_first.index("13") < lead_high_13_first.index("14")


def test_conflicting_phrases_are_distinct_days():
    phrases = conflicting_date_phrases([C13, C14, dict(C13)])
    assert len(phrases) == 2


def test_conflict_lead_ignores_noise_december_4_when_faq_claim_missing():
    """Live failure: Nov. 13 claim + Agenda Dec 4, FAQ November 14th not in claims."""
    lead = conflict_lead_summary([C13, DEC4], PAIRS, BY_ID)
    assert "disagree" in lead.lower()
    assert "13" in lead and "14" in lead
    assert "December" not in lead and "Dec. 4" not in lead and "December 4" not in lead
    assert "Nov. 13" in lead or "Nov. 13, 2026" in lead
    assert "November 14th" in lead


def test_conflict_lead_does_not_prefer_higher_scoring_unrelated_date():
    lead = conflict_lead_summary([DEC4, C13], PAIRS, BY_ID)
    assert "14" in lead
    assert "December" not in lead


def test_conflict_lead_ignores_nov_29_start_date():
    """Nov. 29 is 'accepted starting', not the accessibility request deadline."""
    a11y = dict(
        A11Y_SRC,
        text=(
            A11Y_SRC["text"]
            + " Requests will be accepted starting on Sunday, Nov. 29. "
            + "The concierge phone number will be available at a later date."
        ),
    )
    nov29 = dict(
        text="Requests will be accepted starting on Sunday, Nov. 29.",
        quote="Requests will be accepted starting on Sunday, Nov. 29.",
        alumni_experience=False,
        citation={"doc_id": "official/2026/accessibility-services"},
    )
    pairs = [
        dict(
            outcome="unresolved_contradiction",
            a="page-a11y",
            b="faq-a11y",
            clash=[
                (("date", 11, 13, 2026), ("date", 11, 14, None)),
                (("date", 11, 13, 2026), ("date", 11, 29, None)),
            ],
        )
    ]
    lead = conflict_lead_summary(
        [C13, nov29, DEC4],
        pairs,
        {**BY_ID, "page-a11y": a11y},
    )
    assert "13" in lead and "14" in lead
    assert "29" not in lead
    assert "December" not in lead


TERMS_DUMP = (
    'These AWS All Builders Welcome Grant Program Terms & Conditions (these "Terms") contain the terms. '
    'Participants of the Program will receive the following benefits ("Program Benefits"): '
    "- A full conference pass to the Event you applied for; "
    '- Roundtrip flight between an airport near (within 50 miles of) the address you list in your application and the city of the Event ("Event Location"); and '
    "- Hotel accommodations in Event Location during the Event."
)


def test_coverage_lead_extracts_verified_benefit_bullets():
    claims = [
        dict(
            text=TERMS_DUMP,
            quote=TERMS_DUMP,
        )
    ]
    lead = coverage_lead("Please tell me: What does the All Builders Welcome Grant cover?", claims)
    assert lead
    assert "conference pass" in lead.lower()
    assert "flight" in lead.lower()
    assert "hotel" in lead.lower()
    assert "These AWS All Builders Welcome" not in lead
    assert coverage_lead("When is the deadline?", claims) is None
