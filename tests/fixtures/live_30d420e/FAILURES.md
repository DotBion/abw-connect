# Remaining failures / defects @30d420e

Count: 12 (FAIL + PASS-WITH-DEFECTS)

## [FAIL] grant_11.json
- Q: What does the grant cover for re:Invent?
- score: reason=refused P/F/H=False/False/False repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
- summary: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- refused=True kind=answer outcome=Compatible generator=llm:bedrock:amazon.nova-lite-v1:0
- dropped(2): [{'text': 'The grant covers your re:Invent registration.', 'reason': 'claim wording is not supported by the quoted span'}, {'text': 'The grant covers access to sessions.', 'reason': 'claim is not entailed by the quoted span'}]
- llm_attempts: [{'attempt': 1, 'parsed': 'json', 'generator': None, 'error': None, 'generator_error': None}]

## [FAIL] grant_13.json
- Q: Can you summarize ABW grant coverage?
- score: reason=refused P/F/H=False/False/False repaired=False short=False required=['flight', 'hotel', 'pass'] scoped=False
- summary: "I couldn't find this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- refused=True kind=answer outcome=None generator=None

## [FAIL] grant_16.json
- Q: List what the ABW Grant covers.
- score: reason=missing:flight,hotel P/F/H=True/False/False repaired=True short=True required=['flight', 'hotel', 'pass'] scoped=False
- summary: 'The ABW Grant covers a full conference pass to the event you applied for.'
- refused=False kind=answer outcome=Compatible generator=llm:bedrock:amazon.nova-lite-v1:0
- claims(1):
  - text='The ABW Grant covers a full conference pass.'
    quote='A full conference pass to the Event you applied for'
- dropped(1): [{'text': 'The ABW Grant covers a full conference pass, roundtrip flight, and hotel accommodations.', 'reason': 'summary mentions hotel not present in any verified claim'}]
- llm_attempts: [{'attempt': 1, 'parsed': 'repaired', 'generator': None, 'error': None, 'generator_error': None}, {'attempt': 'short_answer', 'parsed': 'answer_only', 'generator': None, 'error': None, 'generator_error': None}]

## [FAIL] venue_02.json
- Q: When moving between conference venues, what buffer does the guidance recommend?
- score: para1 reason=refused text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- summary: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- refused=True kind=answer outcome=Compatible generator=llm:bedrock:amazon.nova-lite-v1:0
- llm_attempts: [{'attempt': 1, 'parsed': 'json', 'generator': None, 'error': None, 'generator_error': None}, {'attempt': 2, 'parsed': 'json', 'generator': None, 'error': None, 'generator_error': None}, {'attempt': 3, 'parsed': 'json', 'generator': None, 'error': None, 'generator_error': None}]

## [FAIL] venue_04.json
- Q: What travel time should I allow when going between venues at the conference?
- score: para3 reason=refused text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- summary: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- refused=True kind=answer outcome=Compatible generator=llm:bedrock:amazon.nova-lite-v1:0
- llm_attempts: [{'attempt': 1, 'parsed': 'json', 'generator': None, 'error': None, 'generator_error': None}, {'attempt': 2, 'parsed': 'json', 'generator': None, 'error': None, 'generator_error': None}, {'attempt': 3, 'parsed': 'json', 'generator': None, 'error': None, 'generator_error': None}]

## [PASS-WITH-DEFECTS] access_01.json
- Q: What is the accessibility services request deadline for re:Invent 2026?
- score: nov13=True nov14=True dec4=False dump=False nov14_quoted=False reason=incomplete_evidence:nov14_quote
- summary: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- refused=False kind=answer outcome=Unresolved contradiction generator=llm:bedrock:amazon.nova-lite-v1:0
- claims(2):
  - text='The deadline for all accessibility services requests is Nov. 13, 2026.'
    quote='The deadline for all requests is Nov. 13, 2026. Requests received after this date cannot be guaranteed'
  - text='The deadline for all requests is Nov. 13, 2026.'
    quote='The deadline for all requests is Nov. 13'
- dropped(1): [{'text': 'The deadline for all accessibility services requests is Nov. 13, 2026.', 'reason': 'replaced: unresolved contradiction'}]
- llm_attempts: [{'attempt': 1, 'parsed': 'json', 'generator': None, 'error': None, 'generator_error': None}]

## [FAIL] access_02.json
- Q: When do accessibility accommodation requests need to be submitted?
- score: nov13=True nov14=False dec4=False dump=False nov14_quoted=False reason=empty_summary_missing_both_dates
- summary: ''
- refused=False kind=answer outcome=Compatible generator=llm:bedrock:amazon.nova-lite-v1:0
- claims(1):
  - text='The deadline for all requests is Nov. 13, 2026.'
    quote='The deadline for all requests is Nov. 13'
- dropped(2): [{'text': 'Accessibility accommodation requests need to be submitted by Nov. 13, 2026.', 'reason': "summary uses question terms ['accommodation', 'submitted', 'accessibility'] not in verified claims"}, {'text': 'Accessibility accommodation requests need to be submitted by Nov. 13, 2026.', 'reason': "summary uses question terms ['accommodation', 'submitted', 'accessibility'] not in verified claims"}]
- llm_attempts: [{'attempt': 1, 'parsed': 'json', 'generator': None, 'error': None, 'generator_error': None}, {'attempt': 'short_answer', 'parsed': 'answer_only', 'generator': None, 'error': None, 'generator_error': None}]

## [PASS-WITH-DEFECTS] access_03.json
- Q: What are the accessibility request deadlines?
- score: nov13=True nov14=True dec4=False dump=False nov14_quoted=False reason=incomplete_evidence:nov14_quote
- summary: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- refused=False kind=answer outcome=Unresolved contradiction generator=llm:bedrock:amazon.nova-lite-v1:0
- claims(2):
  - text='The deadline for all accessibility requests is Nov. 13, 2026.'
    quote='The deadline for all requests is Nov. 13'
  - text='The deadline for all requests is Nov. 13, 2026.'
    quote='The deadline for all requests is Nov. 13'
- dropped(1): [{'text': 'The deadline for all accessibility requests is Nov. 13, 2026.', 'reason': 'replaced: unresolved contradiction'}]
- llm_attempts: [{'attempt': 1, 'parsed': 'json', 'generator': None, 'error': None, 'generator_error': None}]

## [FAIL] access_04.json
- Q: By when must I request accessibility services for re:Invent?
- score: nov13=True nov14=False dec4=False dump=False nov14_quoted=False reason=summary_missing:nov14
- summary: 'You must request CART services by Nov. 13, 2026.'
- refused=False kind=answer outcome=Compatible generator=llm:bedrock:amazon.nova-lite-v1:0
- claims(1):
  - text='You must request CART services by Nov. 13, 2026.'
    quote='The deadline for all requests is Nov. 13'
- dropped(8): [{'text': 'You must request accessible transportation by Nov. 29, 2026.', 'reason': 'claim is not entailed by the quoted span'}, {'text': 'You must request a sighted guide service by Nov. 13, 2026.', 'reason': 'claim is not entailed by the quoted span'}, {'text': 'You must request mobility devices by Nov. 13, 2026.', 'reason': "claim states count(s) ['13'] not in the quoted span"}]
- llm_attempts: [{'attempt': 1, 'parsed': 'json', 'generator': None, 'error': None, 'generator_error': None}, {'attempt': 'short_answer', 'parsed': 'answer_only', 'generator': None, 'error': None, 'generator_error': None}]

## [FAIL] student1_01.json
- Q: Can students apply for the All Builders Welcome Grant?
- score: reason=refused text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- summary: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- refused=True kind=answer outcome=Compatible generator=llm:bedrock:amazon.nova-lite-v1:0
- dropped(1): [{'text': 'Students can apply for the All Builders Welcome Grant.', 'reason': 'claim is not entailed by the quoted span'}]
- llm_attempts: [{'attempt': 1, 'parsed': 'json', 'generator': None, 'error': None, 'generator_error': None}]

## [FAIL] student2_01.json
- Q: Are university students eligible for the ABW Grant?
- score: reason=refused text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- summary: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- refused=True kind=answer outcome=Compatible generator=llm:bedrock:amazon.nova-lite-v1:0
- dropped(2): [{'text': 'The grant terms do not specify if university students are eligible.', 'reason': 'claim negation is not in the quoted span'}, {'text': 'The grant terms do not specify if university students are eligible.', 'reason': 'claim negation is not in the quoted span'}]
- llm_attempts: [{'attempt': 1, 'parsed': 'json', 'generator': None, 'error': None, 'generator_error': None}, {'attempt': 2, 'parsed': 'json', 'generator': None, 'error': None, 'generator_error': None}, {'attempt': 3, 'parsed': 'json', 'generator': None, 'error': None, 'generator_error': None}]

## [FAIL] elig_01.json
- Q: Who is eligible for the All Builders Welcome Grant?
- score: reason=missing_age_21 text="I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- summary: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- refused=True kind=answer outcome=Compatible generator=llm:bedrock:amazon.nova-lite-v1:0
- dropped(4): [{'text': 'Eligible applicants must not have previously accepted a grant.', 'reason': 'claim is not entailed by the quoted span'}, {'text': 'Eligible applicants must not be an employee of AWS or its affiliates.', 'reason': 'claim is not entailed by the quoted span'}, {'text': 'Eligible applicants must not be an employee of an illegal entity.', 'reason': 'claim is not entailed by the quoted span'}]
- llm_attempts: [{'attempt': 1, 'parsed': 'json', 'generator': None, 'error': None, 'generator_error': None}]
