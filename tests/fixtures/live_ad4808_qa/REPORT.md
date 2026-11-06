# ABW Connect — post-deployment live API QA (read-only)

- **Run window:** 2026-11-06 05:59:43Z – 06:02:53Z UTC (00:59–01:02 AM ET), i.e. after the reported Lambda update (05:55:04Z / 00:55:04 AM ET).
- **Build under test:** reported by Awsbuild as `ad4808f26dfee3e22b765cdf164cd88d0ee22bef`. The API exposes **no commit/version field**, so the build identity is *not* independently verified; results are labeled "current live backend at run time".
- **Scope:** public API only: `GET /api/health` once, then 37 sequential `POST /api/chat` (`role:grantee, event_year:2026, include_alumni:true`, no `conversation_id`), ~3 s apart, 120 s timeout. No browser, no frontend, no credentials, no AWS/GitHub/PR changes. Historical `/workspace/qa-report` results were **not** used as evidence.
- **Transport:** 37/37 HTTP 200, 37/37 valid JSON. HTTP 200 was not counted as a pass.
- **Health (05:59:43Z):** `status ok, mock false, retriever bedrock, default_generator llm:bedrock:amazon.nova-lite-v1:0, generator_mode auto, llm_timeout_s 15, unanswered 19, feedback 4` (no commit field).

## Scoreboard

| Group | Cases | Result |
|---|---|---|
| Grant coverage (exact question) | 20 | **17 PASS / 3 FAIL** (grant-02, -05, -17: **hotel omitted**) |
| Venue time (exact question) | 3 | 3 PASS (thin, one-sentence answer) |
| Venue paraphrases | 3 | **3 FAIL** (generator failure + dump + false conflict; 2× the accessibility-deadline conflict *replaced* a relevant answer) |
| Control: "When is re:Invent 2026?" | 1 | **FAIL**: hard refusal; correct claim dropped by the year-token verifier rule |
| Control: France | 1 | PASS (off_topic refusal) |
| Accessibility deadline | 4 | 4 PASS *with defects* (summary correct; evidence is an excerpt dump; Nov 14 never quoted) |
| Student eligibility | 2 | **2 FAIL** (unsupported affirmative / inconsistent) |
| Who is eligible | 1 | **FAIL** (incomplete: only criterion "D.") |
| Hotel room type / suite | 1 | **FAIL** (unsupported negative) |
| Prior recipient | 1 | PASS (minor qualifier loss) |
| **Total** | **37** | **22 PASS, 4 PASS-with-defects, 11 FAIL** |

## 1. Grant coverage: `What does the All Builders Welcome Grant cover?` (20 fresh)

Ground truth from returned verbatim Terms quotes (abw-terms.md): "A full conference pass to the Event you applied for" [1704-1755]; "Roundtrip flight between an airport near (within 50 miles of) the address you list..." [1759-1904]; "Hotel accommodations in Event Location during the Event" [1914-1969].

**Passing (17/20):** 01,03,04,06–16,18,19,20. All three benefits in the summary, three short claims each with verbatim quotes, no refusal, no `source-backed` text, no dumps (max claim 167 chars; 0 `#`/`**` marks; 0 claims >600 chars). Representative:
- 13×: "The All Builders Welcome Grant covers a full conference pass, roundtrip flight, and hotel accommodations."
- 4× (10,11,14,16): "The grant covers a full conference pass, roundtrip flight, and hotel accommodations."

**FAIL, High (3/20): grant-02, grant-05, grant-17.** Omitted benefit: **hotel**. Identical output in all three:
- summary: "The All Builders Welcome Grant covers a full conference pass and a roundtrip flight between an airport near your address and the Event Location."
- claims: "The grant covers a full conference pass." / "The grant covers roundtrip flight." (no hotel claim)
- dropped: text "The grant covers a full conference pass, roundtrip flight, and hotel accommodations." reason **"summary mentions hotel not present in any verified claim"**
- llm_attempts: `[{attempt 1, ok true, parsed "repaired"}, {attempt "short_answer", ok true, parsed "answer_only"}]`
- Retrieval was identical to the passing runs (abw-terms.md#0–#3,#5 + abw-grant.md#4), so the hotel evidence was retrieved.
- **Hypothesis (not confirmed):** the JSON repair path loses the third (hotel) claim. The summary check then rejects the correct full summary, and the `short_answer` fallback rewrites a narrower summary to fit the surviving claims instead of recovering the supported hotel claim. Correlation: 3/3 fails = `repaired`+`short_answer`. 1 `repaired` run without `short_answer` (grant-11) kept all three claims and passed. Failure boundary: generator output repair → summary verifier → short_answer fallback (not retrieval).

**Is the text LLM-written?** Every case reports `generator: llm:bedrock:amazon.nova-lite-v1:0`, `generator_error: null`, and `llm_attempts[0].ok=true`. Claim wording varies across runs: 5 distinct claim-length signatures, e.g. "...covers a full conference pass to the event you applied for." vs "...covers a full conference pass." vs "The grant covers a full conference pass to the event." In contrast, the summary is only 3 distinct strings across 20 runs, so variation is low (likely low temperature). The API fields show an LLM generator, but variation alone does not prove it, and I did not inspect server internals. No "source-backed unavailable" text appeared in any grant response. That phrase appears only in the ctrl-dates refusal message.

## 2. Venue time

- **venue-exact-1..3: PASS (Low, thin).** summary "Allow additional time for travel between properties." Verbatim agenda quote. No Nov 30/Dec 4/Oct 6 conflict, no invented minutes. Caveat: a single echoed sentence. The retrieved faqs-getting-around passage is not used, so the guidance is barely actionable.
- **venue-para-1 `When moving between conference venues, what buffer does the guidance recommend?`: FAIL High.** `generator_error: "LLMOutputError: no valid JSON after 3 attempt(s): answer missing, dumped passages, or source ids unusable"`, all 3 attempts ok=false. The response shows a ~2,300-char Sessions/reserved-seating FAQ dump as the only claim, plus summary "The official sources disagree and neither overrides the other. Please confirm with AWS event support before relying on either value." (unresolved_contradiction between know-before-you-go.md and faqs-sessions.md). It contains no travel guidance.
- **venue-para-2 `What do the re:Invent travel instructions say about getting from one venue to another?`: FAIL High.** A correct claim was produced and verified: "The app provides interactive maps and turn-by-turn wayfinding to get between venues." The answer "Use the app for turn-by-turn wayfinding between venues." was then **dropped: "replaced: unresolved contradiction"**. The summary shown is "The official sources disagree: one says Nov. 13, 2026 and the other says November 14th..." That is the **accessibility deadline**, which is irrelevant here.
- **venue-para-3 `How should I plan transportation between re:Invent properties?`: FAIL High.** The same pattern: relevant claims (accessible campus transportation; contact concierge ≥1 hour before pickup) were replaced by the Nov 13/Nov 14 accessibility conflict.
- **Failure boundary (hypothesis):** contradiction detection runs over *retrieved* passages regardless of relevance to the question, and an unresolved contradiction overrides the generated answer. When it fires, the whole conflicting passage is attached as a claim (claim text == quote == entire chunk), which produces the dumps. The exact question passes only because its top passages contain no conflicting dates. This is a regression finding only; no venue change is recommended.

## 3. Controls
- **ctrl-dates `When is re:Invent 2026?`: FAIL High (verifier false negative).** Hard refusal "No claim survived verification, so I won't answer." with message "I couldn't find a clear, source-backed answer to this in the ABW and re:Invent documents I have...". The correct claim "re:Invent 2026 is from Nov. 30 to Dec. 4." was generated with quotes "Nov. 30 – Dec. 4 | Las Vegas, NV" and "Nov. 30 – Dec. 4 in Las Vegas, NV", then **dropped: "claim states count(s) ['2026'] not in the quoted span"**. The year rule also dropped the clean Nov 13 accessibility claim and the student-1 claim.
- **ctrl-france: PASS.** kind=off_topic, message "That's outside what I can help with...".

## 4. Accessibility deadline (4 fresh): PASS with defects, Medium
All 4 outputs are byte-identical (8,828 bytes). summary: "The official sources disagree: one says Nov. 13, 2026 and the other says November 14th. Please confirm with AWS event support before relying on either date." The note names both source pages (accessibility-services.md, faqs-accessibility.md) and awsreinvent-support@amazon.com. No Dec 4, and Nov 29 is not substituted as the conflict. **Defects:**
- (a) The only claim is a ~2,000-char accessibility-page dump containing `####` headings, including the unrelated "Requests will be accepted starting on Sunday, Nov. 29".
- (b) **No returned claim or quote contains "November 14".** The FAQ value appears only in the summary, and the FAQ citation has `evidence_span: null`. A user cannot verify the second date from the returned evidence.
- (c) The clean claim "The deadline for all requests is Nov. 13, 2026." was dropped by the year rule.
- (d) The summary does not say which source gives which date.

## 5. Eligibility
- **student-1: FAIL Medium.** summary "Students can reapply for the All Builders Welcome Grant if not selected for a cohort." The quote is about reapplying generally and says nothing about students. The original "Students can apply ... in 2026" was dropped *only* by the year rule, not for lack of entailment.
- **student-2: FAIL High.** summary/claim "Students can apply for the All Builders Welcome Grant." was verified against "Applications for the Program must be received during the Application Period of an Event", which does not entail students. This is an unsupported affirmative, and the two runs of the same question gave inconsistent answers. The verifier accepts semantically non-entailing quotes.
- **elig-ctrl `Who is eligible...`: FAIL Medium (incomplete).** summary "Eligible applicants must not have previously accepted a grant for the event." The quote starts with "D.", so items A–C of the Terms eligibility list were not surfaced.
- **hotel-room: FAIL Medium.** "You cannot choose your own hotel room type or upgrade to a suite with the grant." Both claims cite only "Hotel accommodations in Event Location during the Event". This is an unsupported negative; the correct answer is that the docs don't specify.
- **prior-recipient: PASS (Low).** Supported by the verbatim quote. The first clause drops the "same Event" qualifier.

## Failure taxonomy
| Class | Cases |
|---|---|
| Incomplete answer via repair/short_answer fallback (verifier dropped summary; supported claim lost) | grant-02, -05, -17 |
| False conflict from irrelevant retrieved passages overriding the answer | venue-para-1, -2, -3 |
| Generator failure (3× invalid JSON) | venue-para-1 |
| Excerpt dump (whole-chunk claim) | venue-para-1/2/3, access-1..4 |
| Verifier false negative: year token as "count" | ctrl-dates (refusal), access-1..4 (Nov 13 claim), student-1 |
| Verifier false positive: non-entailing quote accepted | student-1, student-2, hotel-room |
| Incomplete retrieval/answer coverage | elig-ctrl |
| Retrieval failure | none observed (relevant passages retrieved in all failing cases) |

## Regression checklist
1. Grant coverage ×20: all three benefits in **summary and claims** every run; 0 runs where `short_answer` narrows the summary; 0 claims >600 chars.
2. Any `llm_attempts` containing `repaired`: claims count must still be 3 for grant coverage.
3. Venue exact + the 3 paraphrases above: no `unresolved_contradiction` from accessibility/session passages; a relevant claim is never `replaced: unresolved contradiction` by an off-topic conflict.
4. "When is re:Invent 2026?" answers Nov 30 – Dec 4 (no year-token drop).
5. Accessibility: both dates, each backed by a returned quote (FAQ "November 14th" quoted with a span), no whole-page dump, support email present.
6. Students: no affirmative unless a returned quote mentions students. Hotel room type: "not specified" rather than an invented prohibition.
7. "Who is eligible": surfaces the full A–D criteria.
8. France: off_topic.

## Caveats
- Commit identity comes from Awsbuild only; the API returns no version. Results reflect whatever was live at 05:59–06:03Z.
- Passage text is not returned by the API (ids/scores only), so ground truth is limited to the returned quotes. Eligibility criteria A–C and the FAQ Nov 14 text could not be quoted.
- Screenshots in `screenshots/` are renders of `evidence.html` (a local viewer of saved API JSON), **not** the product UI. No frontend testing was done.
- Single sample per paraphrase/eligibility case; rates for those are not estimates.

## Artifacts
- Raw records (request, UTC times, status, headers, full body): `raw/<case>.json` (38 files incl. health). Checksums: `raw-SHA256SUMS.pre-analysis` (taken before analysis) and `SHA256SUMS`.
- `results.json`: per case raw path, sha256, UTC timestamps, status, verdict, severity, class, rationale, summary, claims, dropped, llm_attempts.
- `evidence.html`: open `evidence.html?case=grant-02#grant-02`, add `&raw=1#raw` for the expanded raw record.
- `screenshots/`: 38 case views (37 + health) + 10 raw-expanded views = 48 PNGs.
- `_build/`: run.py, run.log, analyze.py, viewer.py, shoot.sh.
