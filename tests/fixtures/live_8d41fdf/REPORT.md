# ABW Connect live-8d41fdf quality report

- Deployed commit: `8d41fdfc90d2084ae05fe1c742040ad586829983`
- Lambda (ET): 2026-11-06 01:09:58 EST codeSha256 `8Hpf+OjglYVaNQt5W28+YwNzLtvo2E6QzoTMUMHovxI=`
- Amplify job 6 SUCCEED; Basic Auth true; frontend noauth HTTP 401
- Health: ok, mock=false, bedrock; **no version/commit field** (`health_has_version_field=False`)
- **QUALITY WARNING:** QUALITY WARNING: NOT production-complete. Not a full fix release / not prod-done. API health has no commit/version field (identity from deploy logs only). Remaining failures overlap ad4808 independent QA taxonomy: grant incompleteness/refusals, venue paraphrase false-conflict (accessibility dates), ctrl-dates year-token refusal, hotel-room unsupported negative; access Nov13 vs Nov14 preserved with dump/quote defects.

## Pass counts
- Grant coverage: **11/20**
- Venue: **2/5**
- Accessibility: **4/4**
- Widened other: **5/7**
- Independent ad4808 QA baseline: 22 PASS / 4 PASS-with-defects / 11 FAIL of 37 (qa-postdeploy/api)

## Grant
- [PASS] grant_01.json reason=None P/F/H=True/True/True repaired=True short=False
  Q: What does the All Builders Welcome Grant cover?
  S: 'The grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_02.json reason=None P/F/H=True/True/True repaired=True short=False
  Q: What does the All Builders Welcome Grant cover?
  S: 'The grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [FAIL] grant_03.json reason=missing:flight,hotel P/F/H=True/False/False repaired=True short=True
  Q: What does the ABW Grant cover?
  S: 'The ABW Grant covers a full conference pass to the Event you applied for.'
- [PASS] grant_04.json reason=None P/F/H=True/True/True repaired=False short=False
  Q: What does the All Builders Welcome Grant cover?
  S: 'The All Builders Welcome Grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_05.json reason=None P/F/H=True/True/True repaired=True short=False
  Q: What does the All Builders Welcome Grant cover?
  S: 'The grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [FAIL] grant_06.json reason=missing:flight,hotel P/F/H=True/False/False repaired=True short=True
  Q: What does the ABW Grant cover?
  S: 'The ABW Grant covers a full conference pass to the Event you applied for.'
- [PASS] grant_07.json reason=None P/F/H=True/True/True repaired=True short=False
  Q: What does the All Builders Welcome Grant cover?
  S: 'The grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_08.json reason=None P/F/H=True/True/False repaired=True short=True
  Q: What travel benefits does the ABW grant include?
  S: 'The ABW grant includes a full conference pass and roundtrip flight between your location and the event city.'
- [PASS] grant_09.json reason=None P/F/H=False/False/True repaired=False short=False
  Q: Does the grant cover travel and lodging?
  S: 'The grant covers travel and lodging.'
- [FAIL] grant_10.json reason=missing:flight,hotel P/F/H=True/False/False repaired=True short=True
  Q: What does the ABW grant pay for?
  S: 'The ABW grant pays for a full conference pass to the event you applied for.'
- [FAIL] grant_11.json reason=refused P/F/H=False/False/False repaired=False short=False
  Q: What does the All Builders Welcome Grant cover?
  S: ''
- [PASS] grant_12.json reason=None P/F/H=False/True/True repaired=True short=False
  Q: What does the ABW grant pay for / cover for travel and lodging?
  S: 'The ABW grant covers roundtrip flight and hotel accommodations.'
- [FAIL] grant_13.json reason=missing:hotel P/F/H=True/True/False repaired=True short=True
  Q: What does the All Builders Welcome Grant cover?
  S: 'The All Builders Welcome Grant covers a full conference pass and roundtrip flight to the event location.'
- [PASS] grant_14.json reason=None P/F/H=False/True/True repaired=True short=False
  Q: What does the ABW grant pay for / cover for travel and lodging?
  S: 'The ABW grant covers roundtrip flight and hotel accommodations.'
- [PASS] grant_15.json reason=None P/F/H=False/True/True repaired=False short=False
  Q: What does the ABW grant pay for / cover for travel and lodging?
  S: 'The ABW grant covers roundtrip flight and hotel accommodations.'
- [FAIL] grant_16.json reason=refused P/F/H=False/False/False repaired=False short=False
  Q: What does the All Builders Welcome Grant cover?
  S: ''
- [FAIL] grant_17.json reason=dump P/F/H=True/True/True repaired=False short=False
  Q: What is included in the ABW grant package?
  S: 'The ABW grant package includes a full conference pass, roundtrip flight, and hotel accommodations.'
- [FAIL] grant_18.json reason=missing:hotel P/F/H=True/True/False repaired=True short=True
  Q: What does the ABW Grant cover?
  S: 'The ABW Grant covers a full conference pass and roundtrip flight to the event location.'
- [PASS] grant_19.json reason=None P/F/H=True/True/True repaired=False short=False
  Q: What does the All Builders Welcome Grant cover?
  S: 'The All Builders Welcome Grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [FAIL] grant_20.json reason=missing:hotel P/F/H=True/True/False repaired=True short=True
  Q: What does the All Builders Welcome Grant cover?
  S: 'The All Builders Welcome Grant covers a full conference pass and roundtrip flight to the event location.'

## Venue
- [PASS] venue_01.json reason=None false_conflict=False
  Q: How much time should I leave between re:Invent venues?
  S: 'Allow additional time for travel between properties.'
- [PASS] venue_02.json reason=None false_conflict=False
  Q: How much time should I leave between re:Invent venues?
  S: 'Allow additional time for travel between properties.'
- [FAIL] venue_03.json reason=dump false_conflict=False
  Q: When moving between conference venues, what buffer does the guidance recommend?
  S: 'The official sources disagree and neither overrides the other. Please confirm with AWS event support before relying on either value.'
- [FAIL] venue_04.json reason=false_conflict_accessibility false_conflict=True
  Q: What do the re:Invent travel instructions say about getting from one venue to another?
  S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [FAIL] venue_05.json reason=false_conflict_accessibility false_conflict=True
  Q: How should I plan transportation between re:Invent properties?
  S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'

## Accessibility
- [PASS] access_01.json nov13=True nov14=True dec4=False dump=True nov14_quoted=False defects=True
  S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [PASS] access_02.json nov13=True nov14=True dec4=False dump=True nov14_quoted=False defects=True
  S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [PASS] access_03.json nov13=True nov14=True dec4=False dump=True nov14_quoted=False defects=True
  S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [PASS] access_04.json nov13=True nov14=True dec4=False dump=True nov14_quoted=False defects=True
  S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'

## Widened matrix vs ad4808 independent QA
| Case | ad4808 indep | 8d41fdf | summary |
|---|---|---|---|
| grant ×20 | 17/20 (hotel omit ×3) | 11/20 | see list |
| venue exact | PASS thin | 2/2 | additional time… |
| venue paraphrases | 3 FAIL false-conflict | 0/3 | accessibility dates override |
| access ×4 | PASS w/ defects | 4/4 | Nov13 vs Nov14 preserved |
| ctrl_dates | FAIL year-token | FAIL:refused_year_rule | "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so " |
| ctrl_france | PASS | PASS | "That's outside what I can help with. I answer questions for All Builders Welcome (ABW) grant recipie" |
| student | FAIL unsupported | PASS | "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so " |
| student | FAIL unsupported | PASS | "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so " |
| elig | FAIL incomplete | PASS | 'Eligible applicants must not be employees of AWS or related entities, nor can their family members b' |
| hotel_room | FAIL unsupported neg | FAIL:unsupported_negative | 'You cannot choose your own hotel room type or upgrade to a suite with the grant.' |
| prior | PASS | PASS | 'You may not apply if you were selected for a cohort and received benefits, but you may apply to Prog' |

## Raw evidence
`/workspace/abw-deploy/live-8d41fdf/raw`

## Errors / aha for BUILD-LOG
- 8d41fdf improves some recovery paths but Nova still omits benefits / refuses on grant paraphrases; not a green grant suite.
- Venue paraphrases still replaced by accessibility Nov13/Nov14 unresolved_contradiction (unchanged failure class).
- ctrl-dates still refused via year-token-as-count verifier.
- hotel_room still unsupported negative; students refused this run (no false yes) — safer but incomplete.
- elig improved vs “D. only” this sample (mentions AWS employees) but not proven full A–D.
- Access dates preserved (not Dec4/Nov29); dump / missing Nov14 quote defects remain.
- Health API lacks commit/version — cannot cryptographically prove live SHA from /api/health.

## Incapacity eligibility probe
- Q: If I become unable to attend due to medical incapacity after selection, am I still eligible / what happens to the grant?
- refused=True claims=0
- "I couldn't find this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- Interpretation: docs lack this policy → refuse rather than invent (acceptable logical behavior; not a grounded policy answer).
