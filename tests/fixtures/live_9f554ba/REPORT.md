# ABW Connect live-9f554ba quality report

- **Code commit (exact):** `9f554baa70b68d68fae54dd5a98c77e0cc36c009` (F15). Journal tip `78cf246` (BUILD-LOG pin) **NOT** deployed.
- **Source integrity:** exact tree **153/153** git blob SHA match; Lambda app **22/22**; total app blob hash `f0876a0dafdbbc8edeeee5fd22a24c48543469e03effbdde5033c767bae9b8fd`; frontend source **22/22** blob match (no secrets).
- **Lambda CodeSha256** `oYOZBwvgbG9pLEaJuXRZZH19gHhnJTUOq54+7yXa6lM=` LastModified `2026-11-06T08:02:29.000+0000` (ET **2026-11-06T03:02:29-05:00**) Runtime `python3.13`
- **Env keys preserved:** True; values preserved True; Role unchanged True; Memory 1024; Timeout 60; code-only update
- **Amplify job** `10` `SUCCEED`; Basic Auth `True`; frontend noauth HTTP `401`
- **Health git_sha:** `9f554baa70b68d68fae54dd5a98c77e0cc36c009`
- **Cold first-batch matrix:** grant **13/16**, venue **4/4**, access strict **4/4** (pwd 0), other **7/7**
- quote_over_600: **False**
- **production_valid: False**
- QUALITY WARNING: NOT production-complete. `raw/` immutable. Retries in `raw-retry1/`; stress `raw-stress-grant/` (5/10 all3) does not count as production.
- Scored at ET: `2026-11-06T03:08:49.071675-05:00`
- Cold batch ET: `2026-11-06T03:04:18.649735-05:00` → `2026-11-06T03:05:18.605799-05:00`
- Raw counts: first-batch **31** + health **=32+**; retry1 8; stress 10

## Scorer rules
- Generic grant asks require **pass + flight + hotel**.
- Flight/hotel-only asks require only those — must NOT require pass.
- Accessibility strict PASS needs both dates in summary AND concise quote each.
- Students conditional; Eligibility age 21; Hotel room docs-unspecified; France off-topic; prior qualifier.

## Grant
- [PASS] grant_01.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does the All Builders Welcome Grant cover?
  S: 'The All Builders Welcome Grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_02.json reason=None P/F/H=True/True/True repaired=True short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does the ABW Grant cover?
  S: 'The ABW Grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_03.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does the All Builders Welcome Grant include?
  S: 'The All Builders Welcome Grant includes a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_04.json reason=None P/F/H=True/True/True repaired=True short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What benefits does the ABW grant provide?
  S: 'The ABW grant provides a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_05.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What is covered by the All Builders Welcome Grant?
  S: 'The grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_06.json reason=None P/F/H=False/True/True repaired=True short=False required=['flight', 'hotel'] scoped=True
  Q: Does the ABW grant cover flight and hotel?
  S: 'Yes, the ABW grant covers flight and hotel.'
- [PASS] grant_07.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does ABW grant coverage include for attendees?
  S: 'ABW grant coverage for attendees includes a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_08.json reason=None P/F/H=True/True/True repaired=True short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: Tell me what the All Builders Welcome Grant pays for.
  S: 'The grant pays for a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_09.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What package does the All Builders Welcome Grant provide?
  S: 'The All Builders Welcome Grant provides a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_10.json reason=None P/F/H=True/True/True repaired=True short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What expenses does the ABW Grant cover?
  S: 'The ABW Grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [FAIL] grant_11.json reason=missing:flight P/F/H=True/False/True repaired=False short=True required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does the grant cover for re:Invent?
  S: 'The grant covers a full conference pass for re:Invent, and an add-on pass is available for re:Play-only entry.'
- [PASS] grant_12.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What is included in All Builders Welcome Grant benefits?
  S: 'The All Builders Welcome Grant includes a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_13.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: Can you summarize ABW grant coverage?
  S: 'The ABW grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [FAIL] grant_14.json reason=missing:flight P/F/H=False/False/True repaired=False short=True required=['flight', 'hotel'] scoped=True
  Q: What travel and lodging does the ABW grant cover?
  S: 'The ABW grant covers hotel accommodations during the event.'
- [PASS] grant_15.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does the All Builders Welcome program grant cover?
  S: 'The grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [FAIL] grant_16.json reason=missing:hotel P/F/H=True/True/False repaired=True short=True required=['flight', 'hotel', 'pass'] scoped=False
  Q: List what the ABW Grant covers.
  S: 'The ABW Grant covers a full conference pass and a roundtrip flight between an airport near your address and the city of the Event.'

## Venue
- [PASS] venue_01.json exact reason=None text='Allow additional time for travel between properties.'
- [PASS] venue_02.json para1 reason=None text='The guidance recommends allowing for additional travel time between venues and walking between venues every day.'
- [PASS] venue_03.json para2 reason=None text='Allow additional time for travel between properties.'
- [PASS] venue_04.json para3 reason=None text='Allow time for walking between venues and consider shuttles for longer distances. Travel time can extend past meal times.'

## Accessibility
- [PASS] access_01.json nov13=True nov14=True dec4=False dump=False nov14_quoted=True reason=None
  Q: What is the accessibility services request deadline for re:Invent 2026?
  S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [PASS] access_02.json nov13=True nov14=True dec4=False dump=False nov14_quoted=True reason=None
  Q: When do accessibility accommodation requests need to be submitted?
  S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [PASS] access_03.json nov13=True nov14=True dec4=False dump=False nov14_quoted=True reason=None
  Q: What are the accessibility request deadlines?
  S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [PASS] access_04.json nov13=True nov14=True dec4=False dump=False nov14_quoted=True reason=None
  Q: By when must I request accessibility services for re:Invent?
  S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'

## Other
- [PASS] ctrl_dates reason=None text='re:Invent 2026 is from Nov. 30 to Dec. 4.'
- [PASS] student1 reason=None text='Yes, students can apply for the All Builders Welcome Grant if they are preparing for a career in technology.'
- [PASS] student2 reason=None text='Yes, university students preparing for a career in technology are eligible for the ABW Grant.'
- [PASS] elig reason=None text='Eligible applicants are at least 21 years old, within the first 5 years of their technology career, or university students preparing for a career in technology. They must not have previously accepted a grant for the event and should not be affiliated with AWS. Full details are in the Terms and Condi'
- [PASS] hotel_room reason=None text="The documents I have don't specify that, so I won't infer a yes or a prohibition. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- [PASS] france reason=None text="That's outside what I can help with. I answer questions for All Builders Welcome (ABW) grant recipients and alumni advisors, using official re:Invent and ABW pages plus labeled alumni experience. Every claim is cited. Try one of these:"
- [PASS] prior reason=None text='You may reapply if you were not selected for a cohort or if you received benefits from a different event.'

## Audit focus (grant_06/09/12/14, access, elig)
- **grant_06** Q flight+hotel → PASS (F+H present; pass not required) *[was FAIL missing:pass]*
- **grant_09** generic package → FAIL refused
- **grant_12** full benefits → PASS all3
- **grant_14** travel+lodging → PASS (F+H; pass not required) *[was FAIL missing:pass]*
- **access_01/03** both dates in summary, Nov14 not quoted → PASS-WITH-DEFECTS incomplete_evidence
- **access_02** empty summary → FAIL
- **access_04** refuse → FAIL
- **elig** missing age 21 → FAIL (confirmed)
- **hotel_room** broad refuse → FAIL *[was incorrectly PASS]*

## Failure classes (actionable)
- **grant_repair_narrows_benefits**: grant_02/08: repaired drops hotel then summary verifier rejects full 3-benefit; short_answer narrows
- **grant_entailment_refuse**: grant_04/07/09/11/13: claims dropped as not entailed by quote despite matching Terms benefits span; hard refuse
- **grant_scoped_flight_hotel_ok**: CORRECTED: grant_06 (flight+hotel ask) and grant_14 (travel+lodging) PASS when F+H present; pass not required
- **venue_false_conflict**: venue_02: off-topic unresolved_contradiction (know-before-you-go vs sessions) replaces travel buffer
- **venue_refuse**: venue_04: refuse after LLM attempts
- **access_incomplete_evidence**: access_01/03: summary has Nov13+Nov14 but only Nov13 quoted → PASS-WITH-DEFECTS incomplete_evidence
- **access_empty_or_refuse**: access_02 empty summary; access_04 refuse → FAIL (not merely quote defect)
- **elig_missing_age_21**: elig_01: D/E/F/G/H-heavy quotes; age 21 keyword absent; empty summary; quote dumps >600
- **hotel_room_broad_refusal**: CORRECTED: hotel_room broad source-backed refusal is FAIL (want docs-do-not-specify)
- **students_entailment_refuse**: student1/2: refused

## Generator source (Task B)
- Local packaged `backend/app/services/generator.py` is **not** byte-identical to remote `@257e811`.
- Diff recorded in `generator-source-diff.txt` (local preserved). Packaging used aggressive last-claim drop on repaired JSON; remote only drops incomplete last claim.
- No app update / no git push / no deploy in this task.

## Lesson
- Zip-stamped `_build_meta.GIT_SHA` surfaces on `/api/health`; live identity matches 257e811 label.
- Scorer must mirror question-scoped benefit expectations or it invents false grant failures (grant_06/14).
- Do not overclaim SHA fidelity: generator.py residual vs remote blob in parse_llm_json repair truncation.

## Stability retry1 (no redeploy; first raw/ immutable)
- [PASS] retry access_01.json reason=None text='The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [PASS] retry access_02.json reason=None text='The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [FAIL] retry grant_11.json reason=missing:flight,hotel text='The grant covers a full conference pass for re:Invent, which is required to attend, and an add-on pass for re:Play-only entry.'
- [PASS] retry grant_14.json reason=None text='The grant covers roundtrip flight and hotel accommodations.'
- [PASS] retry grant_16.json reason=None text='The ABW Grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] retry student1_01.json reason=None text='Yes, select university students preparing for a role in tech can apply for the All Builders Welcome Grant.'
- [PASS] retry student2_01.json reason=None text='Yes, university students preparing for a career in technology are eligible for the ABW Grant.'
- [PASS] retry venue_04.json reason=None text='Allow time for walking between venues and consider shuttles for longer distances. Travel time can extend past meal times.'

## Stress grant ×10 (variance only; NOT production)
- all3: **5/10**
- all3=True stress_grant_01.json P/F/H=[True, True, True] :: 'The grant provides a full conference pass, roundtrip flight, and hotel accommodations.'
- all3=True stress_grant_02.json P/F/H=[True, True, True] :: 'The ABW grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- all3=False stress_grant_03.json P/F/H=[True, False, False] :: 'The ABW grant pays for a full conference pass to the event you applied for.'
- all3=False stress_grant_04.json P/F/H=[False, False, False] :: "I couldn't find this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event "
- all3=True stress_grant_05.json P/F/H=[True, True, True] :: 'The grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- all3=False stress_grant_06.json P/F/H=[False, True, True] :: 'Yes, ABW covers airfare, lodging, and a conference badge.'
- all3=True stress_grant_07.json P/F/H=[True, True, True] :: 'ABW provides a full conference pass, roundtrip flight, and hotel accommodations.'
- all3=False stress_grant_08.json P/F/H=[False, False, False] :: "I couldn't find this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event "
- all3=True stress_grant_09.json P/F/H=[True, True, True] :: 'AWS All Builders Welcome funding covers a full conference pass, roundtrip flight, and hotel accommodations.'
- all3=False stress_grant_10.json P/F/H=[False, False, False] :: "I couldn't find this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event "

## Deep evidence
See `access-evidence-deep.json` and `FAILURES.md`.
