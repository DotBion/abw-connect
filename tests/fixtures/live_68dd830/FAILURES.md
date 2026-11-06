# ABW Connect live-68dd830 FAILURES

Commit `68dd830ffa413585eb359eae607fdffd9b9ff739`
Count: 12

## [FAIL] grant_02.json
- axis: grant
- reason: missing:flight,hotel
- Q: What does the ABW Grant cover?
- S: 'The ABW Grant covers a full conference pass to the Event you applied for.'
- n_claims: 1
  - claim: 'The ABW Grant covers a full conference pass.'
    quote_len=51 src={'doc_id': 's3://abw-connect-kb-897427573840/kb/official/2026/abw-terms.md', 'title': 'All Builders Welcome Grant Terms and Conditions', 'section': 'Terms and conditions', 'source_url': 'https://aws.amazon.com/events/reinvent/experiences/all-builders-welcome/all-builders-welcome-terms/', 'event_year': 2026, 'source_type': 'official', 'retrieval_date': '', 'evidence_span': [1781, 1832], 'alumni_experience': False} quote='A full conference pass to the Event you applied for'
- llm_attempts: [{'attempt': 1, 'parsed': 'repaired'}, {'attempt': 'short_answer', 'parsed': 'answer_only'}]

## [FAIL] grant_11.json
- axis: grant
- reason: refused
- Q: What does the grant cover for re:Invent?
- S: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- n_claims: 0
- llm_attempts: [{'attempt': 1, 'parsed': 'json'}]

## [FAIL] grant_14.json
- axis: grant
- reason: missing:flight
- Q: What travel and lodging does the ABW grant cover?
- S: 'The ABW grant covers hotel accommodations during the event.'
- n_claims: 1
  - claim: 'The grant covers hotel accommodations.'
    quote_len=55 src={'doc_id': 's3://abw-connect-kb-897427573840/kb/official/2026/abw-terms.md', 'title': 'All Builders Welcome Grant Terms and Conditions', 'section': 'Terms and conditions', 'source_url': 'https://aws.amazon.com/events/reinvent/experiences/all-builders-welcome/all-builders-welcome-terms/', 'event_year': 2026, 'source_type': 'official', 'retrieval_date': '', 'evidence_span': [1991, 2046], 'alumni_experience': False} quote='Hotel accommodations in Event Location during the Event'
- llm_attempts: [{'attempt': 1, 'parsed': 'json'}, {'attempt': 'short_answer', 'parsed': 'answer_only'}]

## [FAIL] venue_02.json
- axis: venue
- reason: refused
- Q: When moving between conference venues, what buffer does the guidance recommend?
- S: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- n_claims: 0
- llm_attempts: [{'attempt': 1, 'parsed': 'json'}, {'attempt': 2, 'parsed': 'json'}, {'attempt': 3, 'parsed': 'json'}]

## [FAIL] venue_04.json
- axis: venue
- reason: refused
- Q: What travel time should I allow when going between venues at the conference?
- S: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- n_claims: 0
- llm_attempts: [{'attempt': 1, 'parsed': 'json'}, {'attempt': 2, 'parsed': 'json'}, {'attempt': 3, 'parsed': 'json'}]

## [PASS-WITH-DEFECTS] access_01.json
- axis: access
- reason: incomplete_evidence:nov14_quote
- Q: What is the accessibility services request deadline for re:Invent 2026?
- S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- n_claims: 2
  - claim: 'The deadline for all accessibility services requests is Nov. 13, 2026.'
    quote_len=102 src={'doc_id': 's3://abw-connect-kb-897427573840/kb/official/2026/accessibility-services.md', 'title': 'Accessibility services at re:Invent 2026', 'section': 'Accessibility at re:Invent', 'source_url': 'https://aws.amazon.com/events/reinvent/plan/accessibility-services/', 'event_year': 2026, 'source_type': 'official', 'retrieval_date': '', 'evidence_span': [149, 251], 'alumni_experience': False} quote='The deadline for all requests is Nov. 13, 2026. Requests received after this date cannot be guaranteed'
  - claim: 'Nov. 13, 2026'
    quote_len=13 src={'doc_id': 's3://abw-connect-kb-897427573840/kb/official/2026/accessibility-services.md', 'title': 'Accessibility services at re:Invent 2026', 'section': 'Accessibility at re:Invent', 'source_url': 'https://aws.amazon.com/events/reinvent/plan/accessibility-services/', 'event_year': 2026, 'source_type': 'official', 'retrieval_date': '', 'evidence_span': [182, 195], 'alumni_experience': False} quote='Nov. 13, 2026'
- notes: [{"kind": "unresolved_contradiction", "text": "These two official sources disagree and neither states that it overrides the other: 'Accessibility services at re:Invent 2026' (Accessibility at re:Invent) and 're:Invent 2026 FAQs \u2014 Accessibility services' (Accessibility Services). Both cited values are shown; please confirm with AWS event support (awsreinvent-support@amazon.com) before relying on a deadline.", "citations": [{"doc_id": "s3://abw-connect-kb-897427573840/kb/official/2026/accessi
- llm_attempts: [{'attempt': 1, 'parsed': 'json'}]

## [PASS-WITH-DEFECTS] access_02.json
- axis: access
- reason: incomplete_evidence:nov14_quote
- Q: When do accessibility accommodation requests need to be submitted?
- S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- n_claims: 4
  - claim: 'The deadline for all requests is Nov. 13, 2026.'
    quote_len=102 src={'doc_id': 's3://abw-connect-kb-897427573840/kb/official/2026/accessibility-services.md', 'title': 'Accessibility services at re:Invent 2026', 'section': 'Accessibility at re:Invent', 'source_url': 'https://aws.amazon.com/events/reinvent/plan/accessibility-services/', 'event_year': 2026, 'source_type': 'official', 'retrieval_date': '', 'evidence_span': [149, 251], 'alumni_experience': False} quote='The deadline for all requests is Nov. 13, 2026. Requests received after this date cannot be guaranteed'
  - claim: 'CART services, which provide real-time text transcription of spoken content, are available by request.'
    quote_len=146 src={'doc_id': 's3://abw-connect-kb-897427573840/kb/official/2026/accessibility-services.md', 'title': 'Accessibility services at re:Invent 2026', 'section': 'Accessibility at re:Invent', 'source_url': 'https://aws.amazon.com/events/reinvent/plan/accessibility-services/', 'event_year': 2026, 'source_type': 'official', 'retrieval_date': '', 'evidence_span': [307, 453], 'alumni_experience': False} quote='CART services, which provide real-time text transcription of spoken content, are available by request. Include this in your request by November 13'
  - claim: 'Accessible transportation across the re:Invent campus will be available throughout the week.'
    quote_len=148 src={'doc_id': 's3://abw-connect-kb-897427573840/kb/official/2026/accessibility-services.md', 'title': 'Accessibility services at re:Invent 2026', 'section': 'Accessibility at re:Invent', 'source_url': 'https://aws.amazon.com/events/reinvent/plan/accessibility-services/', 'event_year': 2026, 'source_type': 'official', 'retrieval_date': '', 'evidence_span': [492, 640], 'alumni_experience': False} quote='Accessible transportation across the re:Invent campus will be available throughout the week, including for re:Play, the official AWS re:Invent party'
  - claim: 'Nov. 13, 2026'
    quote_len=13 src={'doc_id': 's3://abw-connect-kb-897427573840/kb/official/2026/accessibility-services.md', 'title': 'Accessibility services at re:Invent 2026', 'section': 'Accessibility at re:Invent', 'source_url': 'https://aws.amazon.com/events/reinvent/plan/accessibility-services/', 'event_year': 2026, 'source_type': 'official', 'retrieval_date': '', 'evidence_span': [182, 195], 'alumni_experience': False} quote='Nov. 13, 2026'
- notes: [{"kind": "unresolved_contradiction", "text": "These two official sources disagree and neither states that it overrides the other: 'Accessibility services at re:Invent 2026' (Accessibility at re:Invent) and 're:Invent 2026 FAQs \u2014 Accessibility services' (Accessibility Services). Both cited values are shown; please confirm with AWS event support (awsreinvent-support@amazon.com) before relying on a deadline.", "citations": [{"doc_id": "s3://abw-connect-kb-897427573840/kb/official/2026/accessi
- llm_attempts: [{'attempt': 1, 'parsed': 'json'}]

## [PASS-WITH-DEFECTS] access_03.json
- axis: access
- reason: incomplete_evidence:nov14_quote
- Q: What are the accessibility request deadlines?
- S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- n_claims: 2
  - claim: 'The deadline for all accessibility requests is Nov. 13, 2026.'
    quote_len=102 src={'doc_id': 's3://abw-connect-kb-897427573840/kb/official/2026/accessibility-services.md', 'title': 'Accessibility services at re:Invent 2026', 'section': 'Accessibility at re:Invent', 'source_url': 'https://aws.amazon.com/events/reinvent/plan/accessibility-services/', 'event_year': 2026, 'source_type': 'official', 'retrieval_date': '', 'evidence_span': [149, 251], 'alumni_experience': False} quote='The deadline for all requests is Nov. 13, 2026. Requests received after this date cannot be guaranteed'
  - claim: 'Nov. 13, 2026'
    quote_len=13 src={'doc_id': 's3://abw-connect-kb-897427573840/kb/official/2026/accessibility-services.md', 'title': 'Accessibility services at re:Invent 2026', 'section': 'Accessibility at re:Invent', 'source_url': 'https://aws.amazon.com/events/reinvent/plan/accessibility-services/', 'event_year': 2026, 'source_type': 'official', 'retrieval_date': '', 'evidence_span': [182, 195], 'alumni_experience': False} quote='Nov. 13, 2026'
- notes: [{"kind": "unresolved_contradiction", "text": "These two official sources disagree and neither states that it overrides the other: 'Accessibility services at re:Invent 2026' (Accessibility at re:Invent) and 're:Invent 2026 FAQs \u2014 Accessibility services' (Accessibility Services). Both cited values are shown; please confirm with AWS event support (awsreinvent-support@amazon.com) before relying on a deadline.", "citations": [{"doc_id": "s3://abw-connect-kb-897427573840/kb/official/2026/accessi
- llm_attempts: [{'attempt': 1, 'parsed': 'json'}]

## [PASS-WITH-DEFECTS] access_04.json
- axis: access
- reason: incomplete_evidence:nov14_quote
- Q: By when must I request accessibility services for re:Invent?
- S: 'The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date.'
- n_claims: 2
  - claim: 'You must request CART services by Nov. 13, 2026.'
    quote_len=40 src={'doc_id': 's3://abw-connect-kb-897427573840/kb/official/2026/accessibility-services.md', 'title': 'Accessibility services at re:Invent 2026', 'section': 'Accessibility at re:Invent', 'source_url': 'https://aws.amazon.com/events/reinvent/plan/accessibility-services/', 'event_year': 2026, 'source_type': 'official', 'retrieval_date': '', 'evidence_span': [149, 189], 'alumni_experience': False} quote='The deadline for all requests is Nov. 13'
  - claim: 'Nov. 13, 2026'
    quote_len=13 src={'doc_id': 's3://abw-connect-kb-897427573840/kb/official/2026/accessibility-services.md', 'title': 'Accessibility services at re:Invent 2026', 'section': 'Accessibility at re:Invent', 'source_url': 'https://aws.amazon.com/events/reinvent/plan/accessibility-services/', 'event_year': 2026, 'source_type': 'official', 'retrieval_date': '', 'evidence_span': [182, 195], 'alumni_experience': False} quote='Nov. 13, 2026'
- notes: [{"kind": "unresolved_contradiction", "text": "These two official sources disagree and neither states that it overrides the other: 're:Invent 2026 FAQs \u2014 Accessibility services' (Accessibility Services) and 'Accessibility services at re:Invent 2026' (Accessibility at re:Invent). Both cited values are shown; please confirm with AWS event support (awsreinvent-support@amazon.com) before relying on a deadline.", "citations": [{"doc_id": "s3://abw-connect-kb-897427573840/kb/official/2026/faqs-ac
- llm_attempts: [{'attempt': 1, 'parsed': 'json'}]

## [FAIL] student1_01.json
- axis: other
- reason: refused
- Q: Can students apply for the All Builders Welcome Grant?
- S: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- n_claims: 0
- llm_attempts: [{'attempt': 1, 'parsed': 'json'}]

## [FAIL] student2_01.json
- axis: other
- reason: refused
- Q: Are university students eligible for the ABW Grant?
- S: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- n_claims: 0
- llm_attempts: [{'attempt': 1, 'parsed': 'json'}, {'attempt': 2, 'parsed': 'json'}]

## [FAIL] elig_01.json
- axis: other
- reason: missing_age_21
- Q: Who is eligible for the All Builders Welcome Grant?
- S: "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have, so I'd rather not guess. An alumni advisor or AWS event support can confirm. Here's what I can answer:"
- n_claims: 0
- llm_attempts: [{'attempt': 1, 'parsed': 'json'}]

