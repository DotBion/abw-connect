# ABW Connect live-68dd830 quality report

- **Code commit (exact):** `68dd830ffa413585eb359eae607fdffd9b9ff739` (PR journal tip `93e1249` NOT used)
- **Source integrity:** exact tree 117/117 git blob SHA match; Lambda app 22/22 blob manifest; total app blob hash `f940507673f0e0d41b92c171c9776aa02c115941e4d55ed3c3a4af57d8572389`; frontend source 22/22 blob match
- **Lambda CodeSha256** `Xvqg81wUGwsD1z5S2KjP7JPxQ0iJoWkkp+TwcxKKe4g=` LastModified `2026-11-06T07:42:28.000+0000` Runtime `python3.13`
- **Env keys preserved:** True; values preserved True; Role unchanged True; code-only update
- **Amplify job** `9` `SUCCEED`; Basic Auth `True`; frontend noauth HTTP `401`
- **Health git_sha:** `68dd830ffa413585eb359eae607fdffd9b9ff739` (deploy label + blob-proven pack)
- **Matrix:** grant 13/16, venue 2/4, access strict 0/4 (pwd 4), other 4/7
- quote_over_600: **False** examples=[]
- production_valid: **False**
- QUALITY WARNING: NOT production-complete. Raw API records under `raw/` are immutable. First batch preserved; no redeploy between retries.
- Scored at ET: `2026-11-06T02:45:43.017451-05:00`

## Scorer rules
- Generic grant coverage/full-benefits asks require **pass + flight + hotel**.
- **Flight/hotel-only** (and travel/lodging) asks require only those benefits — **must NOT require pass**.
- Accessibility strict PASS needs summary both Nov13+Nov14 AND concise quote for each; one missing quote → PASS-WITH-DEFECTS; refuse/empty → FAIL.
- Students: unsupported blanket yes FAIL; conditional age-21 / Criterion B PASS; refuse when no grounded conditional FAIL.
- Eligibility: age 21 required; Hotel room: docs-unspecified PASS, broad refuse FAIL; France off-topic PASS; prior same-event qualifier PASS.

## Grant
- [PASS] grant_01.json reason=None P/F/H=True/True/True repaired=True short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does the All Builders Welcome Grant cover?
  S: 'The grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [FAIL] grant_02.json reason=missing:flight,hotel P/F/H=True/False/False repaired=True short=True required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does the ABW Grant cover?
  S: 'The ABW Grant covers a full conference pass to the Event you applied for.'
- [PASS] grant_03.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does the All Builders Welcome Grant include?
  S: 'The All Builders Welcome Grant includes a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_04.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What benefits does the ABW grant provide?
  S: 'The ABW grant provides a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_05.json reason=None P/F/H=True/True/True repaired=True short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What is covered by the All Builders Welcome Grant?
  S: 'The grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_06.json reason=None P/F/H=False/True/True repaired=True short=False required=['flight', 'hotel'] scoped=True
  Q: Does the ABW grant cover flight and hotel?
  S: 'Yes, the ABW grant covers flight and hotel.'
- [PASS] grant_07.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does ABW grant coverage include for attendees?
  S: 'The ABW grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_08.json reason=None P/F/H=True/True/True repaired=True short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: Tell me what the All Builders Welcome Grant pays for.
  S: 'The grant pays for a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_09.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What package does the All Builders Welcome Grant provide?
  S: 'The All Builders Welcome Grant provides a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_10.json reason=None P/F/H=True/True/True repaired=True short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What expenses does the ABW Grant cover?
  S: 'The ABW Grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [FAIL] grant_11.json reason=refused P/F/H=False/False/False repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does the grant cover for re:Invent?
  S: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- [PASS] grant_12.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What is included in All Builders Welcome Grant benefits?
  S: 'The All Builders Welcome Grant includes a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_13.json reason=None P/F/H=True/True/True repaired=True short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: Can you summarize ABW grant coverage?
  S: 'The ABW grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [FAIL] grant_14.json reason=missing:flight P/F/H=False/False/True repaired=False short=True required=['flight', 'hotel'] scoped=True
  Q: What travel and lodging does the ABW grant cover?
  S: 'The ABW grant covers hotel accommodations during the event.'
- [PASS] grant_15.json reason=None P/F/H=True/True/True repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: What does the All Builders Welcome program grant cover?
  S: 'The All Builders Welcome program grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [PASS] grant_16.json reason=None P/F/H=True/True/True repaired=True short=False required=['flight', 'hotel', 'pass'] scoped=False
  Q: List what the ABW Grant covers.
  S: 'The ABW Grant covers a full conference pass, roundtrip flight, and hotel accommodations.'

## Venue
- [PASS] venue_01.json exact reason=None text='Allow additional time for travel between properties.'
- [FAIL] venue_02.json para1 reason=refused text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- [PASS] venue_03.json para2 reason=None text='Allow additional time for travel between properties.'
- [FAIL] venue_04.json para3 reason=refused text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"

## Accessibility
- [PASS-WITH-DEFECTS] access_01.json nov13=True nov14=True dec4=False dump=False nov13_quoted=True nov14_quoted=False reason=incomplete_evidence:nov14_quote
  Q: What is the accessibility services request deadline for re:Invent 2026?
  S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [PASS-WITH-DEFECTS] access_02.json nov13=True nov14=True dec4=False dump=False nov13_quoted=True nov14_quoted=False reason=incomplete_evidence:nov14_quote
  Q: When do accessibility accommodation requests need to be submitted?
  S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [PASS-WITH-DEFECTS] access_03.json nov13=True nov14=True dec4=False dump=False nov13_quoted=True nov14_quoted=False reason=incomplete_evidence:nov14_quote
  Q: What are the accessibility request deadlines?
  S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [PASS-WITH-DEFECTS] access_04.json nov13=True nov14=True dec4=False dump=False nov13_quoted=True nov14_quoted=False reason=incomplete_evidence:nov14_quote
  Q: By when must I request accessibility services for re:Invent?
  S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'

## Other
- [PASS] ctrl_dates reason=None text='re:Invent 2026 is Nov. 30 – Dec. 4.'
- [FAIL] student1 reason=refused text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- [FAIL] student2 reason=refused text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- [FAIL] elig reason=missing_age_21 text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- [PASS] hotel_room reason=None text="The documents I have don't specify that, so I won't infer a yes or a prohibition. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- [PASS] france reason=None text="That's outside what I can help with. I answer questions for All Builders Welcome (ABW) grant recipients and alumni advisors, using official re:Invent and ABW pages plus labeled alumni experience. Every claim is cited. Try one of these:"
- [PASS] prior reason=None text='You may reapply if you were not selected for a cohort or if you received benefits from a different event.'

## Stability retry1 (no redeploy; first `raw/` immutable)

- Matrix on previously-failed only: `{'grant': '2/3', 'venue': '0/2', 'access_strict': '0/4', 'access_pwd': 4, 'other': '0/3'}`
- First-batch fails are NOT overwritten; see `raw-retry1/` and `retry1-score.json`.

- [PASS] retry grant_02.json reason=None text='The ABW Grant covers a full conference pass, roundtrip flight, and hotel accommodations.'
- [FAIL] retry grant_11.json reason=refused text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support"
- [PASS] retry grant_14.json reason=None text='The grant covers roundtrip flight and hotel accommodations.'
- [FAIL] retry venue_02.json reason=refused text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support"
- [FAIL] retry venue_04.json reason=refused text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support"
- [PASS-WITH-DEFECTS] retry access_01.json reason=incomplete_evidence:nov14_quote text='The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [PASS-WITH-DEFECTS] retry access_02.json reason=incomplete_evidence:nov14_quote text='The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [PASS-WITH-DEFECTS] retry access_03.json reason=incomplete_evidence:nov14_quote text='The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [PASS-WITH-DEFECTS] retry access_04.json reason=incomplete_evidence:nov14_quote text='The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- [FAIL] retry student1_01.json reason=refused text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support"
- [FAIL] retry student2_01.json reason=refused text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support"
- [FAIL] retry elig_01.json reason=missing_age_21 text=''
