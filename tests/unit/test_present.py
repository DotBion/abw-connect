from app.services.present import conflict_lead_summary, conflicting_date_phrases


C13 = dict(
    text="The deadline for all requests is Nov. 13, 2026.",
    quote="The deadline for all requests is Nov. 13, 2026.",
    alumni_experience=False,
)
C14 = dict(
    text="All requests must be received by November 14th.",
    quote="all requests must be received by November 14th.",
    alumni_experience=False,
)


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
