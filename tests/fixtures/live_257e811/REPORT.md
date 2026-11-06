# ABW Connect live-257e811 quality report (scorer-corrected)

- Deployed commit: `257e811001fd67df330cadd243e03e2df7265037`
- Lambda CodeSha256 `l+TZp+y1Pr4HieXevk53KM7C/9vRFM4DDt0+w+dr1ew=` LastModified `2026-11-06T06:57:18.000+0000`
- Amplify job 7 SUCCEED; Basic Auth True; frontend noauth HTTP 401
- Health git_sha: `257e811001fd67df330cadd243e03e2df7265037` (zipstamp; env keys unchanged)
- Matrix: grant 9/16, venue 2/4, access strict 0/4 (pwd 2), other 3/7
- quote_over_600: **True** examples=[('elig_01.json', 624, 276, 'Your spouse, domestic partner, parent, grandparent, sibling, child, or grandchil'), ('elig_01.json', 697, 72, 'You may not be an employee of an entity engaged in any illegal activity.'), ('elig_01.json', 900, 179, 'You may not be an employee of an entity that is subject to sanctions or otherwis')]
- production_valid: **False**
- QUALITY WARNING: NOT production-complete. Scorer corrected for scoped grant asks + access evidence + hotel_room refusal policy. App/AWS unchanged.

## Scorer corrections (raw requests immutable)
- Generic grant coverage/full-benefits asks still require **pass + flight + hotel**.
- **Flight/hotel-only** (and travel/lodging) asks require only those benefits — **must NOT require pass**.
- Accessibility: refuse or no-dates summary → **FAIL**; summary both dates but only one quoted → **PASS-WITH-DEFECTS** incomplete evidence.
- Eligibility: consistent **age 21** keyword check (not `agencies` / evidence_span false friends).
- Unsupported room-type: broad “what I can answer” refusal is **FAIL**; off-topic refuse remains PASS.

## Grant
- [PASS] grant_01.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does the All Builders Welcome Grant cover?
  S: 'The All Builders Welcome Grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [FAIL] grant_02.json reason=missing:flight,hotel P/F/H=True/False/False repaired=True short=True required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does the ABW Grant cover?
  S: 'The ABW Grant covers a full conference pass to the Event you applied for.'
- [PASS] grant_03.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does the All Builders Welcome Grant include?
  S: 'The All Builders Welcome Grant includes a full conference pass, roundtrip flight, and hotel accommodations.'
- [FAIL] grant_04.json reason=refused P/F/H=False/False/False repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What benefits does the ABW grant provide?
  S: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- [PASS] grant_05.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What is covered by the All Builders Welcome Grant?
  S: 'The grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_06.json reason=None P/F/H=False/True/True repaired=False short=False required=['flight', 'hotel'] scoped=True
  Q: Does the ABW grant cover flight and hotel?
  S: 'Yes, the ABW grant covers flight and hotel.'
- [FAIL] grant_07.json reason=refused P/F/H=False/False/False repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does ABW grant coverage include for attendees?
  S: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- [FAIL] grant_08.json reason=missing:hotel P/F/H=True/True/False repaired=True short=True required=['flight', 'hotel', 'pass'] scoped=False
  Q: Tell me what the All Builders Welcome Grant pays for.
  S: 'The All Builders Welcome Grant pays for a full conference pass and roundtrip flight.'
- [FAIL] grant_09.json reason=refused P/F/H=False/False/False repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What package does the All Builders Welcome Grant provide?
  S: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- [PASS] grant_10.json reason=None P/F/H=True/True/True repaired=True short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What expenses does the ABW Grant cover?
  S: 'The ABW Grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [FAIL] grant_11.json reason=refused P/F/H=False/False/False repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does the grant cover for re:Invent?
  S: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- [PASS] grant_12.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What is included in All Builders Welcome Grant benefits?
  S: 'The All Builders Welcome Grant includes a full conference pass, roundtrip flight, and hotel accommodations.'
- [FAIL] grant_13.json reason=refused P/F/H=False/False/False repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: Can you summarize ABW grant coverage?
  S: "I couldn't find this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- [PASS] grant_14.json reason=None P/F/H=False/True/True repaired=True short=False required=['flight', 'hotel'] scoped=True
  Q: What travel and lodging does the ABW grant cover?
  S: 'The grant covers roundtrip flight and hotel accommodations.'
- [PASS] grant_15.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does the All Builders Welcome program grant cover?
  S: 'The grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_16.json reason=None P/F/H=True/True/True repaired=True short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: List what the ABW Grant covers.
  S: 'The ABW Grant covers a full conference pass, roundtrip flight, and hotel accommodations.'

## Venue
- [PASS] venue_01.json exact reason=None text='Allow additional time for travel between properties.'
- [FAIL] venue_02.json para1 reason=false_conflict_offtopic_sessions text='The official sources disagree and neither overrides the other. Please confirm with AWS event support before relying on either value.'
- [PASS] venue_03.json para2 reason=None text='Allow additional time for travel between properties.'
- [FAIL] venue_04.json para3 reason=refused text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"

## Accessibility
- [PASS-WITH-DEFECTS] access_01.json nov13=True nov14=True dec4=False dump=False nov14_quoted=False reason=incomplete_evidence:nov14_quote
  Q: What is the accessibility services request deadline for re:Invent 2026?
  S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [FAIL] access_02.json nov13=True nov14=False dec4=False dump=False nov14_quoted=False reason=empty_summary_missing_both_dates
  Q: When do accessibility accommodation requests need to be submitted?
  S: ''
- [PASS-WITH-DEFECTS] access_03.json nov13=True nov14=True dec4=False dump=False nov14_quoted=False reason=incomplete_evidence:nov14_quote
  Q: What are the accessibility request deadlines?
  S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [FAIL] access_04.json nov13=False nov14=False dec4=False dump=False nov14_quoted=False reason=refused
  Q: By when must I request accessibility services for re:Invent?
  S: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"

## Other
- [PASS] ctrl_dates reason=None text='re:Invent 2026 is from Nov. 30 to Dec. 4.'
- [FAIL] student1 reason=refused text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- [FAIL] student2 reason=refused text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- [FAIL] elig reason=missing_age_21 text=''
- [FAIL] hotel_room reason=broad_refusal_not_docs_unspecified text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- [PASS] france reason=None text="That's outside what I can help with. I answer questions for All Builders Welcome (ABW) grant recipients and alumni advisors, using official re:Invent and ABW pages plus labeled alumni experience. Every claim is cited. Try one of these:"
- [PASS] prior reason=None text='You may reapply if you were not selected for a cohort.'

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
