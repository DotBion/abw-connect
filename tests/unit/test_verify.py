from app.services.verify import verify, verify_summary


PAGE = (
    "To properly coordinate services, all requests must be received by November 14th. "
    "Requests for services received after this date cannot be guaranteed."
)


def test_quote_must_be_substring():
    ok, why, span = verify(
        "Requests must be received by November 14th.",
        "all requests must be received by November 14th",
        PAGE,
    )
    assert ok, why
    assert span is not None


def test_claim_number_not_in_quote_is_dropped():
    ok, why, _ = verify(
        "Requests must be received by November 13th.",
        "all requests must be received by November 14th",
        PAGE,
    )
    assert not ok
    assert "13" in why


def test_missing_quote_fails():
    ok, why, _ = verify("Anything", "this quote is not on the page", PAGE)
    assert not ok
    assert "substring" in why


def test_summary_cannot_invent_counts():
    ok, why = verify_summary("The deadline is November 99.", ["November 14th"])
    assert not ok
    assert "99" in why


def test_summary_ok_when_numbers_in_quotes():
    ok, why = verify_summary("Requests must arrive by November 14th.", ["November 14th"])
    assert ok, why


def test_period_mismatch_is_dropped():
    ok, why, _ = verify(
        "You have 14 years to book a return flight.",
        "All return flights must be scheduled within 14 days following the last day of the Event",
        "All return flights must be scheduled within 14 days following the last day of the Event, with no exceptions allowed.",
    )
    assert not ok
    assert "year" in why
