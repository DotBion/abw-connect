from app.services.resolver import resolve, slot_of


FAQ = dict(
    id="faq-a11y",
    doc_id="official/2026/faqs-accessibility",
    title="re:Invent 2026 FAQs — Accessibility services",
    section="Accessibility Services",
    source_type="official",
    event_year=2026,
    text="To properly coordinate services, all requests must be received by November 14th. Requests for services received after this date cannot be guaranteed.",
)
A11Y = dict(
    id="page-a11y",
    doc_id="official/2026/accessibility-services",
    title="Accessibility services at re:Invent 2026",
    section="How to request a service",
    source_type="official",
    event_year=2026,
    text="The following services are only available by advance request. The deadline for all requests is Nov. 13, 2026. Requests received after this date cannot be guaranteed.",
)
ALUMNI = dict(
    id="alumni-age",
    doc_id="alumni/2023-newcomers-guide",
    title="Alumni experience",
    section="Personal experience",
    source_type="alumni_experience",
    event_year=2023,
    text="Be at least 18 years old to apply for the grant. This is personal experience.",
)
TERMS = dict(
    id="terms-age",
    doc_id="official/2026/abw-terms",
    title="ABW Terms",
    section="1.1 Participation",
    source_type="official",
    event_year=2026,
    text="A. you are at least 21 years of age; B. you are within the first 5 years of your technology career.",
)


def test_slot_detects_accessibility_deadline():
    assert slot_of(FAQ["text"]) == "accessibility_request_deadline"
    assert slot_of(A11Y["text"]) == "accessibility_request_deadline"


def test_official_nov_13_vs_14_is_unresolved_contradiction():
    res = resolve([FAQ, A11Y], "accessibility")
    assert res["outcome"] == "unresolved_contradiction"
    assert not res["suppressed"]
    kinds = {p["outcome"] for p in res["pairs"]}
    assert "unresolved_contradiction" in kinds


def test_alumni_never_overrides_official_age():
    res = resolve([TERMS, ALUMNI], "eligibility")
    assert ALUMNI["id"] in res["suppressed"]
    assert TERMS["id"] not in res["suppressed"]
    assert res["outcome"] in ("compatible", "official_over_alumni")
    assert any(p["outcome"] == "official_over_alumni" for p in res["pairs"])


def test_compatible_when_same_date():
    twin = dict(A11Y, id="twin", doc_id="other-official", text=FAQ["text"])
    res = resolve([FAQ, twin], "accessibility")
    assert res["outcome"] == "compatible"
