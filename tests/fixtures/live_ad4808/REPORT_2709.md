# ABW Connect live-ad4808 quality report

- Deployed commit: `ad4808f26dfee3e22b765cdf164cd88d0ee22bef` (branch `cursor/abw-connect-mvp-50e0`)
- Lambda update (ET): 2026-11-06 00:55:04 EST
- Amplify job 5 (ET): 2026-11-06 00:55:54 EST → 2026-11-06 00:56:03 EST SUCCEED
- Health: HTTP 200, mock=False, retriever=bedrock, generator=llm:bedrock:amazon.nova-lite-v1:0
- Frontend without credentials: HTTP 401 (Basic Auth remains enabled=True)

## Grant coverage (20 requests, mode=llm, year=2026)
- Quality pass: **20/20**
- Refusals (flagged, not success): **0** (0.0)
- Fails: 0
  - [PASS] grant_01.json: 'The All Builders Welcome Grant covers a full conference pass, roundtrip flight, and hotel accommodations.' reason=None
  - [PASS] grant_02.json: 'The All Builders Welcome Grant covers a full conference pass, roundtrip flight, and hotel accommodations.' reason=None
  - [PASS] grant_03.json: 'The ABW Grant covers a full conference pass to the Event you applied for.' reason=None
  - [PASS] grant_04.json: 'The grant covers a full conference pass, roundtrip flight, and hotel accommodations.' reason=None
  - [PASS] grant_05.json: 'The All Builders Welcome Grant covers a full conference pass, roundtrip flight, and hotel accommodations for the grantee.' reason=None
  - [PASS] grant_06.json: 'The All Builders Welcome Grant covers a full conference pass, roundtrip flight, and hotel accommodations.' reason=None
  - [PASS] grant_07.json: 'The grant covers a full conference pass, roundtrip flight, and hotel accommodations.' reason=None
  - [PASS] grant_08.json: "A full conference pass and a roundtrip flight between an airport near the applicant's address and the event location." reason=None
  - [PASS] grant_09.json: 'Yes, the grant covers travel and lodging.' reason=None
  - [PASS] grant_10.json: 'The ABW grant pays for a full conference pass and roundtrip flight to the event location.' reason=None
  - [PASS] grant_11.json: 'The All Builders Welcome Grant covers a full conference pass, roundtrip flight, and hotel accommodations.' reason=None
  - [PASS] grant_12.json: 'The ABW Grant covers a full conference pass and roundtrip flight to the event location.' reason=None
  - [PASS] grant_13.json: 'The grant covers a full conference pass, roundtrip flight, and hotel accommodations.' reason=None
  - [PASS] grant_14.json: 'The ABW grant covers a full conference pass and a roundtrip flight to the event location.' reason=None
  - [PASS] grant_15.json: 'The All Builders Welcome Grant covers a full conference pass and a roundtrip flight to the event location.' reason=None
  - [PASS] grant_16.json: 'The grant covers a full conference pass, roundtrip flight, and hotel accommodations.' reason=None
  - [PASS] grant_17.json: 'The ABW grant package includes a full conference pass to the Event you applied for.' reason=None
  - [PASS] grant_18.json: 'The ABW grant covers a full conference pass, roundtrip flight, and hotel accommodations.' reason=None
  - [PASS] grant_19.json: 'The All Builders Welcome Grant covers a full conference pass, roundtrip flight, and hotel accommodations.' reason=None
  - [PASS] grant_20.json: 'The All Builders Welcome Grant covers a full conference pass, roundtrip flight, and hotel accommodations.' reason=None

## Venue travel time (5 requests)
- Quality pass: **5/5**
- Refusals: **0**
  - [PASS] venue_01.json clash=False dec4=False nov30=False grounded=True
    text: 'Allow additional time for travel between properties.' reason=None
  - [PASS] venue_02.json clash=False dec4=False nov30=False grounded=True
    text: 'Allow additional time for travel between properties.' reason=None
  - [PASS] venue_03.json clash=False dec4=False nov30=False grounded=True
    text: 'Allow additional time for travel between properties.' reason=None
  - [PASS] venue_04.json clash=False dec4=False nov30=False grounded=True
    text: 'Allow additional time for travel between properties.' reason=None
  - [PASS] venue_05.json clash=False dec4=False nov30=False grounded=True
    text: 'Allow additional time for travel between properties.' reason=None

## Accessibility deadline Nov13 vs Nov14 (4 requests)
- Quality pass: **4/4**
- Refusals: **0**
  - [PASS] access_01.json nov13=True nov14=True dec4=False nov29=False
    text: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.' reason=None
  - [PASS] access_02.json nov13=True nov14=True dec4=False nov29=False
    text: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.' reason=None
  - [PASS] access_03.json nov13=True nov14=True dec4=False nov29=False
    text: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.' reason=None
  - [PASS] access_04.json nov13=True nov14=True dec4=False nov29=False
    text: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.' reason=None

## Notes
- No merge performed.
- AWS Lambda configuration / env preserved (code-only update).
- Amplify Basic Auth preserved (enableBasicAuth true; unauthenticated GET 401).
- Region us-east-1.
- Source materialization: App tree materialized from verified commit ad4808f backend overlays on 7450b56 base (31a2392 docs-only). Zipball unavailable via push token; MCP file contents at SHA used. No clone. No merge. No source edits on this turn.
