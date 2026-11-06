# FAILURES — live-9f554ba cold first batch (immutable)

**production_valid: false**

Code pin: `9f554baa70b68d68fae54dd5a98c77e0cc36c009` (F15). Journal tip `78cf246` is BUILD-LOG-only child of this pin; **not** deployed.
Cold first batch ET start: `2026-11-06T03:04:18.649735-05:00`. Scorer matrix: grant **13/16**, venue **4/4**, access strict **4/4** (pwd 0), other **7/7**.
Generator remained `llm:bedrock:amazon.nova-lite-v1:0`.

## Cold-first FAIL (authoritative)

### grant_11 — false registration context / missing F+H
- **Q:** What does the grant cover for re:Invent?
- **Summary:** The grant covers a full conference pass for re:Invent, and an add-on pass is available for re:Play-only entry.
- **Scorer:** FAIL `missing:flight` (hotel also absent)
- **Mechanism hypothesis:** `retrieve_wrong_faq_cluster` — Bedrock top units were Registration & Passes + Hotels FAQs, not ABW Terms Program Benefits. Intent top-up did not force Terms benefits for this phrasing; model answered from registration pass FAQ (re:Play add-on).
- **Retry1:** still FAIL missing flight+hotel — **stable fail**.

### grant_14 — scoped travel/lodging missing flight
- **Q:** What travel and lodging does the ABW grant cover?
- **Summary:** The ABW grant covers hotel accommodations during the event.
- **Scorer:** FAIL `missing:flight`
- **Mechanism hypothesis:** `sibling_harvest_partial` / `gen_selection_instability` — hotel bound; flight not in cold short answer.
- **Retry1:** PASS F+H — **volatile**; cold-first still counts as fail.

### grant_16 — generic list missing hotel
- **Q:** List what the ABW Grant covers.
- **Summary:** The ABW Grant covers a full conference pass and a roundtrip flight between an airport near your address and the city of the Event.
- **Scorer:** FAIL `missing:hotel`
- **Mechanism hypothesis:** `short_answer_narrowing` — pass+flight present; hotel dropped from summary.
- **Retry1:** PASS P+F+H — **volatile**.

## Deep inspection notes (scorer PASS but reviewed)

### Accessibility 01–04 — PASS with independent dual quotes
- Summary names Nov. 13 and November 14th.
- Claims quote Nov13 from `accessibility-services.md` and Nov14 (`November 14th`) from `faqs-accessibility.md`.
- Independent docs; no >600 dumps.

### Students 1–2 — scorer PASS; residual hard-Yes risk
- Answers start with Yes but include conditional preparing-for-tech language; age 21 in claim blob.
- Label: `hard_yes_with_conditional` — not FAIL under current scorer.

### Venue 01–04 — PASS; no invented numeric minutes

### Stress grant ×10 (NOT production gate)
- all3 regex **5/10**. Confirms remaining grant variance.

## Packaging / deploy integrity
- Exact pack 153/153 blob match; Lambda app 22/22; Amplify job 10 SUCCEED; Basic Auth true; unauth 401.
