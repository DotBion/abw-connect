# ABW Connect engineering journal

Failure log for the source-backed chat path: retrieve → support → resolve → generate → verify → present. Unit/eval results are mock (no AWS). Live Bedrock/Nova results are separate and must not be inferred from mocks.

**Current working tree at time of this note:** F19 local corrections on exact tip `d55b08d8fed3a6edfcd06b0402392089a3516581` (live F18 deploy; see live-d55b08d snapshot). **F19 is offline-only — mock/replay-resolved, not live validated, not production-valid. Do not deploy from this note. PR #1/#2 remain unmerged.**

**Environment replacement (audit, not an application failure):** The assistant code environment / parent box was replaced during audit. Scratch `/workspace` live traces from that box are not reliable or readable afterward. Reproducible evidence must live in Git (`tests/fixtures/live_*`, this journal). Lost local paths are not a product bug.

How to read status:

| Status | Meaning |
| --- | --- |
| Mock-resolved | Regression exists; `pytest` / evals green |
| Live-observed | Seen on AWS with the named commit |
| Live-confirmed-fixed | Repeated live run after the fix did not reproduce |
| Pending live | Fix in tree or remaining gap; not proven on current deploy |

Do not treat a mock pass as production-valid under Nova variation.

## Invariants (source-binding lessons)

1. **The LLM writes every substantive user-facing answer**, including conflict warnings. Retrieval and the verifier are rails. Do not invent a canonical grant sentence, a coverage formatter, a conflict-lead template (even with interpolated dates), or a join of claim texts as the primary reply. Fixed UI/trace status labels belong in View details.
2. **Never use retrieved excerpts as the primary answer or as LLM-failure fallback.** Long Terms/legal dumps were an explicit product failure. Evidence belongs in View details.
3. **If there is no short verified LLM `answer` after bounded retries, refuse or show an unavailable label.** Salvaging with extractive concatenation made the product worse than a refusal.
4. **Verify quotes against stored/retrieved text; snap punctuation and optional connectives; do not snap altered wording, numbers, or dates.**
5. **Conflict presentation is question-scoped and LLM-written.** Genuine official disagreements (for example accessibility Nov. 13 vs November 14th) must appear as an LLM sentence that names both verified values and the uncertainty. Code may extract dates/amounts for verify/repair. Unrelated agenda week dates are not a conflict answer to a travel-time question. A fixed template that replaces the whole answer for even one question still violates the no-hardcoding rule.
6. **Mocks catch schema and presentation bugs. Repeated live trials catch model variation.** A fake Nova client is necessary and insufficient.

## Failures

### F1 — Quote style dropped official Terms evidence

- **Observed:** Live AWS grant-coverage claims dropped as “quote is not a substring”. Nova copied `benefits ('Program Benefits')`; stored source uses double quotes.
- **Root cause:** Exact-substring verify treated quote-character variants as different evidence.
- **Change:** Fold straight/curly and single/double quotes; alphanumeric token locate; snap published quote to the source span. Still reject paraphrases, `Program Perks`, and changed numbers (`50` vs `99`).
- **Verification:** Mock — `tests/unit/test_verify.py` (`test_live_aws_single_vs_double_program_benefits_quotes_match` and neighbors); `tests/integration/test_pipeline.py` (`test_llm_single_quoted_program_benefits_claims_are_kept`). Live — later grant runs succeeded when quotes folded; not the whole story (see F2–F4).
- **Status:** Mock-resolved. Live still depends on Nova producing a short `answer` plus recoverable sources.

### F2 — Bedrock chunk text only (`document_text` empty)

- **Observed:** After quote folding, claims still dropped on AWS. Retrieve returns per-chunk text; local `document_text(doc_id)` is empty.
- **Root cause:** Verifier searched only the first retrieved chunk of a `doc_id`, not sibling chunks of the same document.
- **Change:** `evidence_page()` unions local doc (if any) + current chunk + sibling retrieved chunks.
- **Verification:** Mock — `test_evidence_page_unions_retrieved_chunks_when_local_doc_missing`, `test_grant_coverage_verifies_when_local_document_text_is_empty`.
- **Status:** Mock-resolved.

### F3 — Malformed nested `source` (`unknown source passage`)

- **Observed (pre-`ecfa` QA and live `cover_06`):** `parsed="repaired"`. Claims had correct pass/flight/hotel text but `source` was a Python-repr dict with inner `'source': 'P4.U0'` and `quote=""`. Dropped as unknown source. Sometimes every claim died → refusal; sometimes LLM claims died and extractive fallback ran (F4).
- **Root cause:** `json_repair` nested the claim object into `source`. Passage lookup did `int(source.split(".")[0])` on the dict string.
- **Change:** `normalize_generated_claim` / `source_passage_id` recover `P{n}.U{m}` and nested quotes from dicts and repr strings; if the P-index is unusable, align the quote to retrieved chunks. Prompt: `source` must be a passage id only. Bounded retries on unusable shape.
- **Verification:** Mock — `tests/unit/test_source_recovery.py`; `test_repaired_nested_source_claims_are_verified`. Live at `7450b56` — grant 16/20 produced a short LLM summary (nested-source total-refusal pattern not reported in that batch). Remaining empty summaries: F8.
- **Status:** Mock-resolved. Live nested-source total refusal not seen in the `7450b56` 20-run grant batch; empty `answer` still occurs.

### F4 — Document dump as primary answer (extractive fallback)

- **Observed:** Owner screenshots: grant-coverage question rendered pages of eligibility D–I, disclaimers, liability, §1.7 termination. Benefits appeared mid-dump. Live `cover_06`: `generator=extractive`, `summary=null`, `primary_source=buried_in_long_claims_only`.
- **Root cause:** When LLM output failed verify (empty claims, timeout, or F3), the pipeline swapped in `ExtractiveGenerator` and the UI joined claim texts as the answer. That is retrieved document text, not an answer.
- **Change (wrong, then reverted):** A deterministic `coverage_lead` / `coverageFromClaims` formatter copied benefit bullets into a canonical sentence. Owner: the LLM decides the answer; do not hardcode.
- **Change (kept):** No extractive fallback for LLM mode. No claim-join primary. Dump-shaped `answer` (length / legalese markers) is rejected and retried. Frontend uses only `summary` (or the approved conflict lead). Empty summary → unavailable label, evidence in View details. Timeout/empty claims → friendly refusal.
- **Verification:** Mock — `test_llm_timeout_refuses_instead_of_dumping_excerpts`, `test_llm_empty_claims_refuses_instead_of_dumping_terms`, `test_llm_passage_dump_is_not_used_as_primary_answer`, `test_extractive_grant_cover_does_not_use_terms_dump_as_summary`, `frontend/lib/presentAnswer.test.ts`. Live at `7450b56`: **no Terms/passage dumps observed** in the 20 grant + 5 venue + 4 deadline runs.
- **Status:** Mock-resolved. Live-confirmed-fixed for dumps on that `7450b56` batch. Do not reintroduce excerpt fallback.

### F5 — Summary vs verified claims mismatch

- **Observed:** Long multi-bullet quote missing the word `and` before the hotel bullet failed substring match; hotel claim dropped; summary still said hotel.
- **Root cause:** Verify required a contiguous token sequence; summary check was numbers/periods only.
- **Change:** Optional-connective flex match (do not skip content words or numbers). Summary coverage nouns (hotel / flight / conference pass) must appear in surviving quotes or claim texts.
- **Verification:** Mock — `test_long_quote_missing_and_before_hotel_still_matches`, `test_flex_match_does_not_save_changed_benefit_wording`, `test_summary_drops_hotel_when_hotel_claim_did_not_survive`.
- **Status:** Mock-resolved.

### F6 — False event-date conflict on venue-time questions

- **Observed:** UI for `How much time should I leave between re:Invent venues?` led with “one says December 4 and the other says Nov. 30” plus duplicate official-source boxes. Pre-`ecfa` QA also paired Nov. 29 (“accepted starting”) as a deadline.
- **Root cause:** `slot_of(chunk) or question_topic` made unslotted agenda/FAQ week dates share the question topic, so any two official dates clashed. Presentation then replaced the LLM answer with the conflict lead. Nov. 29 is a start window, not the accessibility deadline.
- **Change:** Date clashes require a real shared slot (e.g. `accessibility_request_deadline`). Duration questions drop date-only clashes. Conflict lead uses resolver records (Nov. 13 vs November 14th), not Agenda Dec 4, and skips start-date windows.
- **Verification:** Mock — `tests/unit/test_resolver.py` venue cases; `tests/unit/test_present.py` Dec 4 / Nov 29; `test_venue_time_llm_does_not_surface_event_date_conflict` and variants; eval `E3` / `E6` in `evals/questions.json`. Live at `7450b56`: venue **4/5** compatible, **0/5** Dec4/Nov30 clash; accessibility **4/4** Nov13+Nov14, no Dec4, no Nov29.
- **Status:** Mock-resolved. Live-confirmed-fixed for the clash on that venue batch. Venue still has a **1/5 refusal** (F8).

### F7 — Support check / score scale (`no_support`)

- **Observed:** On-topic grant questions refused with “couldn’t find this in the documents” when Bedrock scores are 0–1 but mock `ABW_MIN_SCORE` default is 1.5. Natural paraphrases can also fail `_lexical_support` even with retrieved Terms chunks. Live `7450b56` grant **1/20** (`grant_17`).
- **Root cause:** One numeric floor was used for lexical BM25 and Bedrock Retrieve. Distinctive-token coverage required query words like `included` / `pay` / `airfare` / `lodging` / `receive` to appear verbatim in Terms (which say `benefits` / `flight` / `hotel`).
- **Change:** Deployed Lambda still uses `ABW_MIN_SCORE=0.25` (Bedrock 0–1). `EXPAND` now maps those natural grant paraphrases onto Terms tokens. Pizza / off-topic distinctive tokens still fail support. No always-supported shortcut.
- **Verification:** Mock — `tests/unit/test_support.py`; `test_natural_grant_wording_is_not_no_support` (including “Please tell me: What does the All Builders Welcome Grant cover?”); `test_pizza_question_is_not_answered_from_grant_terms`; eval `E8`. `pytest -q`: 87 passed. `PYTHONPATH=backend python3 -m evals.run_evals`: 21 passed.
- **Status:** Mock-resolved. Live `ad4808f` grant **0/20** `no_support` (grant_17 package wording answered, not refused). Support-check class live-confirmed-fixed on that batch; content completeness is F10.

### F8 — Short LLM answer missing / unusable source ids while claims exist

- **Observed (live `7450b56`, grant 20 runs):** 16/20 short summaries (model wording varies; not a single canned line). **3/20 `empty_summary`** (`grant_03`, `grant_08`, `grant_12`) — verified claims possible, primary blank. **1/20 refusal** (`grant_17`). Venue **1/5** (`venue_04`) unusable: document title as `source` on every retry, `outcome=compatible` (not a date clash).
- **Root cause:** (1) Generator treated `bad_source` (title instead of `P{n}.U{m}`) as fatal and discarded the whole attempt even when the quote was in the passage. (2) After dump fallback was removed, Nova sometimes returned verified claims with an empty or dump-shaped `answer`; UI correctly does not concatenate claims, so the card stayed blank. (3) Arbitrary trailing-token drops in `locate()` would have been the wrong way to “fix” quote mismatch — they also accepted altered wording (`Program Perks`, `it's` vs `its`).
- **Change (`ad4808f`, not docs-only `31a2392`):** Recover passage ids from quotes when the model names a title (`bind_claim_source` / `assign_source_from_quote`); keep claims across retries instead of discarding the attempt. If claims verify but `answer` is missing or a dump, one bounded `short_answer` turn writes a sentence from **verified quotes only**. LLM still decides the visible wording. No extractive dump, no canned grant formatter, no claim-join. Genuine unresolved conflicts still replace the summary with the both-values lead. Quote locate strips only source labels (`[P1]`, trailing `(P1)`), not content words.
- **Verification:** Mock — `test_venue_bad_source_every_retry_still_answers`; `test_title_source_does_not_discard_the_whole_llm_attempt`; `test_live_quote_mismatch_p_only_and_curly_quotes_still_verifies`; `test_live_quote_mismatch_p_only_prefix_and_curly_quotes`; `test_empty_llm_answer_recovers_short_summary_from_verified_quotes`; dump path now recovers a short LLM sentence (`test_llm_passage_dump_is_not_used_as_primary_answer`); Perks / `it's` guards still fail (`test_altered_program_benefits_wording_still_fails`, `test_its_contraction_does_not_match_its_without_apostrophe`); accessibility conflict tests unchanged. `pytest -q`: 87 passed. Frontend `npm test`: 19 passed. `tsc --noEmit` clean.
- **Status:** Mock-resolved. Live `ad4808f`: format **20/20 grant, 5/5 venue, 4/4 deadline**; **0 refusals, 0 empty summaries, 0 dumps**. Title-as-source / empty-card class live-confirmed-fixed on that batch. Recovered answers can still be **semantically incomplete** (F10).

### F10 — Recovered short answers omit verified benefits (`ad4808f`)

- **Observed (live `ad4808f`, raw batch `tests/fixtures/live_ad4808/REPORT_2709.md`):** Format quality **20/20 grant, 5/5 venue, 4/4 deadline**. No refusals, no empty cards, no Terms dumps. Semantic misses on grant coverage:
  - `grant_03` (`grant_03_752d.json`) Q *What does the ABW Grant cover?* → “full conference pass to the Event you applied for.” Flight claim dropped (`quote is not a substring`); hotel only in the original LLM `answer`, then `verify_summary` dropped that answer (`summary mentions hotel not present in any verified claim`); `short_answer` rewrote from the surviving pass quote.
  - `grant_08` (`grant_08_9e40.json`) Q *What benefits does the ABW grant include?* → pass + roundtrip flight. No hotel claim survived; original three-benefit `answer` dropped; rewrite from remaining quotes.
  - `grant_17` (`grant_17_f271.json`) Q *What does the ABW grant package include?* → pass only. Same spliced-flight drop as grant_03. Direct `no_support` is fixed; content dropped.
- **Root cause:** (1) Nova often glues the Program Benefits intro onto a **later** bullet, skipping items in between — not a contiguous source span, so flight/hotel claims died. (2) `short_answer` was given **quotes only**, not the question plus verified claim text, so it restated the first surviving fragment. (3) Completeness was not checked against in-scope verified claims (a pass-only sentence could stand in for a coverage question). Must not require hotel on a flight-only question, and must not accept a flight claim whose quote is only the pass bullet.
- **Change (`8d41fdf`, not `ad4808f` and not docs-only `31a2392`):** Locate a quote by its source **suffix** when the intro was spliced (never drop trailing content words). If the match is a list header/bullet, extend through **sibling bullets only** (not the next legal paragraph). Bind URL / title / doc id when `source` is not a P-id, preferring quote alignment so a wrong title cannot steal a Terms quote. Distinctive claim tokens must appear in the snapped span. Rewrite from **question + verified claim text and quote**, two bounded turns, no dump, no canned grant sentence. `summary_covers_question` requires in-scope verified facts; question overlap uses same-fact synonyms (`airfare`/`flight`) not retrieval `EXPAND` (`cover`→hotel). Unrelated venue-time questions still skip agenda date clashes. Empty claims still refuse; claims-exist no longer publishes a first-claim-only rewrite when more verified facts answer the question.
- **Verification:** Mock — `test_live_grant03_spliced_flight_quote_still_verifies`, `test_live_grant03_pass_quote_expands_through_sibling_bullets`, `test_live_grant03_partial_quotes_keep_complete_llm_answer`, `test_live_ad4808_fixture_quotes_now_verify`, `test_rewrite_recovers_when_first_turn_keeps_only_first_claim`, `test_flight_only_intent_does_not_force_hotel_into_answer`, `test_flight_claim_with_pass_only_quote_is_not_verified`, `test_rewrite_does_not_accept_unsupported_invented_facts`, `test_bind_claim_source_recovers_url_and_doc_id`, `test_typed_grant_questions_are_supported_without_blank_or_dump`, existing conflict/venue tests. `pytest -q`: 99 passed. evals: 21 passed. Frontend tests: 19 passed. `tsc --noEmit` clean.
- **Status:** Mock-resolved. **Live-observed on `8d41fdf`:** not a full fix. Grant **11/20** (regression vs `ad4808f` 17/20 format). See F12. Do not treat `ad4808f` or `8d41fdf` as semantically complete.

### F11 — Independent live `ad4808f` 37-call suite (binding, not completeness)

- **Observed (live `ad4808f`, independent of the grant/venue/deadline format batch in F10; raw `tests/fixtures/live_ad4808_qa/REPORT.md`):** 37 calls, **22 pass / 4 defect / 11 fail**. Completeness SHA `8d41fdf` was live-measured later (F12). F11 binding code (`17b43c7`) is still pending live.
  - Grant exact (20): 17 pass; **grant-02/05/17 omit hotel**. Retrieval had the hotel bullet. `llm_attempts` `parsed=repaired` then `short_answer` rewrote from the two surviving claims. QA hypothesis: JSON repair dropped the last (hotel) claim; summary verify then rejected the three-benefit sentence. Not a canned-line failure.
  - Venue exact (3): pass, thin.
  - Venue paraphrases (3): fail. (1) no valid JSON, Sessions FAQ dump as the claim, conflict lead. (2) wayfinding claim verified, then **replaced: unresolved contradiction** with the Nov. 13 / November 14th accessibility deadline. (3) accessible-transport claims overridden by the same deadline clash.
  - Accessibility (4): both dates in the headline (**genuine conflict kept**); evidence is a ~2k-char `####` dump; **November 14 never in a quote**; FAQ `evidence_span` null; clean Nov. 13 claim dropped as year-as-count.
  - Control “When is re:Invent 2026?”: hard refusal. Claim “re:Invent 2026 is from Nov. 30 to Dec. 4.” with quote “Nov. 30 – Dec. 4 | Las Vegas, NV” dropped: `count(s) ['2026']`.
  - Students (2): not entailed by the application-period / reapply sentences; inconsistent; “students” leaked from the question.
  - Who eligible: only criterion D.; A–C missing.
  - Hotel room type: unsupported negative (“cannot… suite”) against the hotel bullet only.
  - Prior recipient: pass, minor “same Event” qualifier loss.
- **Root cause (general, not per-question strings):**
  1. `_numbers` treated calendar years as quote-local counts. Date snippets omit the year that lives in the title / `event_year`.
  2. Date clashes fired on any retrieved pair with a named slot, even when the **question** was travel/wayfinding. Conflict presentation then replaced a relevant LLM answer and attached whole chunks.
  3. Bedrock/extractive units can be whole pages. Claims used the unit as quote (`####` dumps). FAQ Nov. 14 never bound to a sentence, so `evidence_span` was null.
  4. Distinctive overlap was too weak (students/suite) or too late (clip-then-verify dropped a true reapply paragraph). List expand walked **forward first**, so D. ate E–I up to the cap and never captured A–C.
  5. `json_repair` dropped the last claim whenever the body did not end with `}`, including complete hotel claims followed by trailing decode junk.
  6. Sentence clip split on `Nov.` (abbreviation).
- **Change (`17b43c7`, orthogonal to F10 suffix-snap / completeness):** Year tokens may be satisfied by the snapped quote **or** the evidence page (document text, title, `event_year`). Date-only clashes require the question slot to match the conflicting passages; genuine accessibility Nov. 13 vs November 14th still conflicts. Verify on the aligned span, then **clip the published quote** to the supporting sentence — or keep a lettered/bullet **list passage** — never a heading dump; both conflict dates stay as their own sentences with spans. List expand walks **backward first**; only headers / lettered criteria expand to siblings (a lone pass bullet still cannot verify a flight claim). Fragments such as `("Event Location")` expand to the containing line. Claim core tokens (len≥6) plus negation must appear in the span. `json_repair` drops the last claim only if that claim is incomplete. Summary `question=` rejects question-term leakage. No canned grant line, no claim-join primary, no extractive dump fallback.
- **Verification:** Mock — `test_event_year_*`, `test_when_is_reinvent_does_not_refuse_on_year_token`, `test_venue_paraphrases_*`, `test_accessibility_deadline_still_leads_with_both_dates`, `test_student_claim_not_entailed_*`, `test_hotel_suite_*`, `test_who_is_eligible_*`, `test_eligibility_d_quote_expands_to_earlier_list_items`, `test_clip_quote_drops_heading_dump_to_supporting_sentence`, `test_parse_llm_json_repair_does_not_drop_complete_last_claim`, `test_event_location_single_vs_double_quotes_match`; evals E3, E6, E11, **E13–E15**. `pytest -q`: 116 passed. evals: 24 passed. Frontend tests: 19 passed. `tsc --noEmit` clean.
- **Status:** Mock-resolved. **Pending live** (F11 is `17b43c7`, not the `8d41fdf` deploy). The `8d41fdf` live suite **confirms** the F11 classes still fail on that SHA: venue paraphrases overridden by Nov. 13/14, year-token refusal, access dumps / Nov 14 unquoted, suite negative, eligibility not full A–D. Independent of F10 live completeness. Re-run on a deploy of this branch.

### F12 — Live `8d41fdf` production suite (not a green release)

- **Deploy identity (code-only; no IAM / resource-config change):** commit `8d41fdfc90d2084ae05fe1c742040ad586829983`. Lambda 2026-11-06 **01:09:58 EST**, codeSha256 `8Hpf+OjglYVaNQt5W28+YwNzLtvo2E6QzoTMUMHovxI=`. Amplify job **6 SUCCEED**; Basic Auth true; frontend noauth HTTP 401. Health: `ok`, mock=false, bedrock. **`/api/health` had no commit/version field** (`health_has_version_field=False`); SHA is from deploy logs only. Raw report copied to `tests/fixtures/live_8d41fdf/REPORT.md` (source path `/workspace/abw-deploy/live-8d41fdf/` was not mounted on this agent; `RESOURCES.md` / `raw/` were not available here).
- **Observed:** Grant **11/20**. Venue **2/5**. Accessibility **4/4** with dump/quote defects (not a clean pass). Widened other **5/7** if refusals are counted as PASS — **do not**. Not production-complete.
  - Grant pass (11): 01,02,04,05,07,08,09,12,14,15,19. Several are `repaired` without `short_answer` and keep pass+flight+hotel — suffix snap helped when Nova emitted three claims. **grant_08** travel-benefits question: pass+flight, hotel false, marked PASS (question-scoped; hotel not required). **grant_09** “travel and lodging”: summary “covers travel and lodging” with P/F/H False/False/True — thin.
  - Grant fail (9): **03,06,10** missing flight+hotel, pass-only, `repaired`+`short_answer` (same class as ad4808 grant_03). **13,18,20** missing hotel, pass+flight, `repaired`+`short_answer`. **11,16** refused the exact coverage question (`repaired=False`, `short=False`, empty summary) — F8 recurrence; refusal is a **fail**, not a safe green. **17** dump: summary has all three benefits but an overlong claim quote.
  - Venue exact 01–02: pass, thin “additional time…”. Paraphrases 03–05: **fail**. 03 dump + non-date conflict lead. 04–05 **false_conflict_accessibility** (Nov. 13 vs November 14th replaced wayfinding / accessible-transport answers).
  - Access 01–04: both dates, no Dec 4; **dump=True, nov14_quoted=False**. Headline OK; evidence poorly bound. Count as defect, not live-confirmed-fixed for quotes.
  - ctrl_dates: refuse, year-as-count (same class as independent ad4808 QA).
  - ctrl_france: off_topic PASS.
  - student ×2: report matrix PASS — actually **refused** (“couldn't find a clear, source-backed answer”). Safer than the ad4808 false-yes, **not** a grounded answer. Criterion B states university students. Do not score refusal as universal green.
  - elig: report PASS — summary about AWS employees / family (criteria E/F), **not proven A–D** (21 / student-or-career / barriers / prior grant).
  - hotel_room: FAIL unsupported negative against the hotel bullet.
  - prior: PASS (qualifier may still drop “same Event”).
  - Incapacity probe: refused, 0 claims. Docs lack that policy → refuse rather than invent. Acceptable; not a grounded policy answer.
- **Root cause / aha:** `8d41fdf` completeness is **not** a grant-green SHA. Suffix snap + rewrite recovered some three-benefit answers and still lost hotel/flight when those claims never verified; `short_answer` then narrowed. Empty LLM JSON (11/16) still hard-refused instead of binding short official bullets. Stricter distinctive checks stopped the student false-yes **and** refused a question the Terms do answer. Venue/year/dump/suite classes were never fixed on this SHA (that is F11, un-deployed). Scoring refusals as PASS hid student/elig gaps.
- **Change (`257e811`, on top of F11):** (1) If LLM claims are empty and the error is not a timeout, bind **short** overlapping official units (≤400 chars, no `####`/dump markers) and rewrite the visible sentence from those verified units. Discard the dead LLM summary so it cannot be re-justified against unrelated salvage quotes. Timeout still refuses (no Terms dump). (2) `/api/health` `git_sha`: optional env `ABW_GIT_SHA` (hex only) or `_build_meta.py` stamped by `scripts/package_lambda.sh`. Not a secret; no IAM; missing stays `null`. (3) Retrieval `student`→university/eligibility. No canned grant line.
- **Verification:** Mock — `test_llm_empty_claims_refuses_instead_of_dumping_terms` now asserts no dump and no hard refuse when short units exist; timeout test unchanged; `test_health_reports_git_sha_from_env`; student/suite/eligibility/year/venue tests from F11; eval **E16-students**. `pytest -q`: 118 passed. evals: 25 passed. Frontend tests: 20 passed. `tsc --noEmit` clean.
- **Status:** Mock-resolved. **Pending live** on a deploy of this branch. Live-confirmed identity for the failures above is **`8d41fdf`** only. F11 classes are still pending live.

### F13 — Disputed zip-stamp `257e811`: packaging fidelity, not a green F11/F12 release

- **Deploy identity (code-only Lambda 01:57 EST + Amplify job 7; no IAM / resource-config change):** health `git_sha` `257e811001fd67df330cadd243e03e2df7265037`. Lambda LastModified `2026-11-06T06:57:18.000+0000`, codeSha256 `l+TZp+y1Pr4HieXevk53KM7C/9vRFM4DDt0+w+dr1ew=`. Amplify job **7 SUCCEED**; Basic Auth true; frontend noauth HTTP 401. Raw: `tests/fixtures/live_257e811/REPORT.md` + `generator-source-diff.txt` (source path `/workspace/abw-deploy/live-257e811/` was not mounted here).
- **Scorer-corrected live (not production-complete):** grant **9/16**, venue **2/4**, access **strict 0/4** (PWD-with-defects 2/4), other **3/7**. Quote dumps >600 on eligibility. `production_valid=False`.
  - Grant: 01/03/05/10/12/15/16 full P+F+H PASS. **06** flight+hotel-only and **14** travel+lodging PASS when F+H present — **do not require pass**. **02/08** repaired JSON then missing flight/hotel (last-claim drop). **04/07/09/11/13** refused after entailment dropped supported benefits claims (question-echo `attendees` / `coverage` / `package` / `provide`).
  - Venue: 01/03 travel buffer PASS. **02** false conflict (sessions reserved-seat minutes vs travel buffer). **04** refuse.
  - Access: **01/03** both dates in the lead, Nov 14 **not quoted** → PASS-WITH-DEFECTS, not strict PASS. **02** empty summary FAIL. **04** refuse FAIL. Material both-dates is not quote-complete.
  - ctrl_dates PASS (year-from-page). students ×2 **refused** — Terms B names university students; refusal is not a grounded answer and is not a license to invent yes. If age is absent, do not infer they skip 21. elig empty summary, **no age 21**, quotes 624–900 chars. hotel_room **broad “what I can answer” refusal is FAIL** (want docs-don't-specify). france / prior PASS.
- **Root cause / aha (packaging):** `/api/health` `git_sha` is the stamp written into the zip (`_build_meta.py` / `ABW_GIT_SHA`). It labels the intended commit. It does **not** prove packed files equal `git show <sha>:backend/app/...`. Local packaged `generator.py` 18358 bytes (`0d29eb8e…`) vs remote `257e811` blob 18556 bytes (`829c33bf…`), delta **−198**. Packaged `parse_llm_json` used `cut = truncated or not body.rstrip().endswith("}")` and dropped the last claim whenever repaired JSON lacked a trailing `}` — including a complete hotel claim. Git `257e811` only drops an **incomplete** last claim (`incomplete_last`). `scripts/package_lambda.sh` previously copied the **worktree**, so dirty or leftover files shipped under a clean SHA stamp. Other packed files are **unproven**; treat full-tree integrity as staging from here, not “one file only.” This class also means earlier zip-stamped deploys may have been mixed. **Release evidence that health SHA == git SHA applies to the deploy label, not zip integrity.** No swagger / extra AWS surface.
- **Root cause (answer quality, independent of the mixed zip):** F11 core-token entailment (`len>=6` must appear in the span) over-fired on Nova question-echo (`attendees`, `coverage`, `package`, `provide`) even when the quote was the Terms benefits list — hard refuse despite clear grant sources. Unslotted **count** clashes (10-minute reserved seat vs 30–45 travel minutes) inherited the question topic → false venue conflict. Salvage ranked program-name overlap over pass/flight/hotel bullets, so empty-claim recovery missed benefits. Broad hotel-suite questions refused with the generic source-backed line instead of docs-don't-specify. Eligibility list quotes still exceeded 600 chars on live (clip cap was not in the mixed zip).
- **Change (`30d420e`; `parse_llm_json` semantics unchanged):** (1) Pack **`git archive HEAD backend/app` only**. Write `app/_build_manifest.txt` (git blob id per file). `git hash-object` the packed file vs `HEAD:backend/app/...` and **fail the pack** on drift. Stamp `_build_meta.py`. Dirty worktree files are not packed. Do **not** restore `endswith("}")` last-claim cutting. (2) Entailment: question-echo tokens may be absent from the quote; **FACTISH** tokens (hotel / flight / student / suite / pass / negation / numbers) still must appear. Keep the grant supported list; do not force every claim one-by-one; do not accept unsupported student-yes or suite prohibition. (3) Duration questions also skip unslotted minute/hour count clashes; non-date clashes require a native shared slot. (4) Salvage scores expanded question facts over brand-name overlap so empty LLM claims bind pass/flight/hotel bullets, not marketing paragraphs. (5) Room-type/suite with no such fact in claims → refuse `unspecified` (“documents don't specify”). (6) Published list quotes cap at 600 chars after backward list expand (age 21 stays in the eligibility span). Bounded rewrite stays two turns. No canned grant line, no claim-join primary, no extractive dump.
- **Verification:** Mock — `tests/unit/test_package_tree.py` (archive + manifest + `incomplete_last` kept); `test_parse_llm_json_repair_does_not_drop_complete_last_claim`; `test_attendees_question_echo_does_not_drop_benefits_claim`; `test_package_question_echo_does_not_drop_benefits_claim`; `test_unslotted_session_minutes_do_not_conflict_with_travel_buffer`; hotel suite pipeline requires refused + don't-specify; who-eligible quotes <600 and include 21; empty-claims salvage must surface pass+flight+hotel, not dump, not hard-refuse. `pytest -q`: 123 passed. evals: 25 passed. Frontend tests: 20 passed. `tsc --noEmit` clean. **Did not deploy. Did not merge PR #1.**
- **Status:** Packaging **live-confirmed-fixed** on deploy `30d420e` (see F14 live snapshot). Semantic F11/F12 classes were **not** green on that run.

### F14 — Live `30d420e` packaging confirmed; remaining semantic misses

- **Deploy identity (code-only Lambda 02:24 EST + Amplify job 8; no IAM / resource-config change):** exact commit `30d420eb9700b4223ce3882f9871c3386ae58870`. Source integrity **115/115** git blob match; Lambda app **22/22** manifest match; health `git_sha` matches that commit. Lambda LastModified `2026-11-06T07:24:50.000+0000`, codeSha256 `9aB6c4bpqw3eSZtCMWMsdoIJNfSf5KxKfA3kf3l0Rm4=`. Amplify job **8 SUCCEED**; Basic Auth true; frontend noauth HTTP 401. Env keys preserved. Raw: `tests/fixtures/live_30d420e/REPORT.md` + `FAILURES.md` (source path `/workspace/abw-deploy/live-30d420e/` was not mounted here).
- **Scorer-corrected live (not production-complete):** grant **13/16**, venue **2/4**, access **strict 0/4** (PWD 2), other **4/7**. `quote_over_600=False`. `production_valid=False`. hotel_room docs-unspecified **PASS**. Packaging class is done; these 12 rows are answer quality.
  - Grant **11**: JSON claims “registration” / “sessions” not in Terms; both dropped; salvage did not bind Program Benefits (retrieve returned session pages). **13**: `no_support` (`generator=None`) — “summarize … coverage” failed lexical support. **16**: repaired JSON kept pass only; `short_answer` narrowed; sibling flight/hotel never became claims.
  - Venue **02/04**: Compatible (false session conflict gone) but refused after 3 JSON turns. Agenda line “Allow additional time for travel between properties.” exists. Salvage treated `conference` as a required fact and hid the buffer sentence.
  - Access **01/03**: conflict lead has both dates; quotes are only Nov. 13 — FAQ “November 14th” sits after a long service list, prefix clip dropped it. **02**: question “accommodation … submitted” has no `deadline`/`Nov` token so the resolver skipped the date clash; `verify_summary` then dropped the rewrite as question-echo leak → empty summary. **04**: only Nov. 13 CART; FAQ not in the first retrieve; `by when` was not a deadline slot.
  - Students: “Students can apply” not entailed; salvage did not bind criterion B + age 21. student2 invented “do not specify” (unsupported negative). Elig: D/E/G claims not entailed; age 21 absent. Terms A/B are the source.
- **Change (`68dd830`):** (1) One extra retrieve with EXPAND tokens when those facts are missing, and when an accessibility-deadline question has fewer than two dates (`received by November`). (2) After verify, harvest **sibling list items** as their own quotes (`expand_list_span(..., bullets=True)` only here — a pass bullet still cannot entail a flight claim). Coverage questions recover flight/hotel; eligibility/student recover A (21) next to B. (3) Clip a structured list by the claim’s numbers/tokens so November 14th at the end of the FAQ is kept. Resolver injects the containing sentence, not a 480-char prefix. (4) `slot_of`: `submitted` / `by when` count as deadline-ish with accessibility wording. (5) Summary question-echo of non-FACTISH words is allowed (`accommodation`/`submitted`); `student`/`hotel`/`suite` still cannot leak. (6) Salvage no longer requires FACTISH `conference`; EXPAND `coverage`/`summarize`/`buffer`/`moving`. No canned grant sentence, no claim-join primary, no excerpt dump. Suite unspecified unchanged.
- **Verification:** Mock — `test_pass_only_claim_recovers_sibling_flight_and_hotel`; `test_registration_session_claims_fall_back_to_program_benefits`; `test_summarize_coverage_is_not_no_support`; `test_venue_buffer_empty_llm_claims_bind_additional_time`; `test_clip_keeps_november_14_after_accessibility_service_list`; `test_summary_question_echo_accommodation_is_not_a_leak`; `test_accessibility_accommodation_submitted_keeps_both_dates`; student salvage requires 21 + student, not “do not specify”; hotel suite still refused + don’t-specify. `pytest -q`: 130 passed. evals: 25 passed. Frontend tests: 20 passed. `tsc --noEmit` clean. **Did not deploy. Did not merge PR #1.**
- **Status:** Mock-resolved. **Live-observed FAIL** on exact `68dd830` (see F15). Packaging live-confirmed on `30d420e`. Not production-complete.

### F15 — Live `68dd830` not production-valid; intent retrieve + atomic salvage + conflict-date claims

- **Live identity (immutable QA zip; no redeploy by this agent):** exact code commit `68dd830ffa413585eb359eae607fdffd9b9ff739`. Health `git_sha` matches. Source integrity **117/117** git blobs; Lambda app **22/22**; frontend source **22/22**. Lambda LastModified `2026-11-06T07:42:28.000+0000`, codeSha256 `Xvqg81wUGwsD1z5S2KjP7JPxQ0iJoWkkp+TwcxKKe4g=`. Amplify job **9 SUCCEED**. Generator remains `llm:bedrock:amazon.nova-lite-v1:0`. Raw: `tests/fixtures/live_68dd830/{REPORT.md,FAILURES.md,retry1-score.json,raw/}`.
- **Scorer-corrected live (not production-complete):** grant **13/16**, venue **2/4**, access **strict 0/4** (all 4 pass-with-defects), other **4/7**. `quote_over_600=False`. `production_valid=False`. Retry without redeploy recovered grant_02/14 only.
- **Why F14 mocks were green and live still failed (not “the scorer is wrong”):** local BM25 already returns Terms / agenda / FAQ as short heading chunks with `document_text` populated. Live Bedrock returns `s3://…/kb/official/2026/foo.md` ids, fat `#N` units, and empty `document_text` on Lambda (kb is not in the zip). F14 tests therefore never saw: (1) registration FAQs occupying the top-6 so Terms never become active, (2) pass/flight/hotel split across Terms slices so list-walk cannot expand, (3) FAQ November 14th in chunk.text while claims only clip Nov. 13, (4) sessions FAQ containing the buffer sentence inside a >400 unit that also has unrelated bullets. Mock “corrected gaps” were sibling-harvest / clip / EXPAND-overlap on **already-retrieved local sections**. Live missed the retrieve-and-split conditions those tests assumed.

#### Live traces (red-before)

| Case | Live `68dd830` | What the raw record actually shows |
| --- | --- | --- |
| grant_11 | refuse, 0 claims | Passages: faqs-about, faqs-registration, know-before-you-go, **abw-grant**, agenda — **no abw-terms**. Invalid registration claims dropped. `_top_up_hits` treated EXPAND `cover`→pass/hotel overlap with the registration FAQ as enough. No recovery retrieve. |
| grant_02 | pass-only; missing F+H | Terms **were** retrieved (`abw-terms` quote). Harvest did not add sibling flight/hotel (Bedrock split bullets). Retry recovered → selection/gen instability, not missing docs. |
| grant_14 | hotel only; missing flight | Flight claim died `quote is not a substring`. Hotel quote survived. Retry recovered. |
| venue_02/04 | refuse after 3 JSON; `generator_error`; **dropped=[]** | Getting-around + sessions retrieved; **agenda not in the 6**. Sessions FAQ *does* contain “allow for additional travel time between venues.” Salvage returned nothing: fat unit >400, and `_atomic_units` returned other bullets only, skipping the non-bullet buffer sentence. Adjacent venue_01/03 succeeded on the same agenda line. Never invent numeric minutes. |
| access_01–04 | PWD: lead names Nov. 13 **and** November 14th; **both claims cite Nov. 13**; second claim is duplicate `Nov. 13, 2026` | Notes cite accessibility-services.md **and** faqs-accessibility.md. Dropped is only `replaced: unresolved contradiction` (the LLM summary). **No dropped November 14th claim.** Locate-prefix was a hypothesis only; injection never produced a FAQ quote. `conflict_lead_summary` reads November 14th from **chunk.text**, not from verified claims. |
| student1/2 | refuse, empty “Here's what I can answer:” | Terms retrieved. Claim “Students can apply” vs Application Period quote → not entailed. Salvage empty (fat eligibility blob). Must not blanket yes; bind A (21) + B (university student) and answer conditionally. |
| elig_01 | refuse; missing_age_21 | D–I claims quoted from D onward, not entailed. Age 21 never bound. Fat A–I unit skipped at >400. |

#### Change (`9f554ba`)

1. **S3 doc ids:** `canonical_doc_id()` maps `s3://bucket/kb/official/2026/foo.md#N` onto local `official/2026/foo` so tests (and any host that still has kb/) can `document_text`. Live Lambda still has no kb in the zip — recovery cannot depend on full-doc remap.
2. **Intent top-up:** Program Benefits means roundtrip **or** (pass+flight) **or** (flight+hotel), not “pass and hotel-transfer” in a registration FAQ. Duration top-up requires the word **additional**, not merely “properties” (getting-around shuttles).
3. **`_splice_intent_chunks`:** if Terms / agenda / second deadline date ranked 7th after top-up, keep those units even when `select_chunks` cap is 6.
4. **Atomic units:** union bullets **and** sentences so a fat sessions FAQ still yields the buffer sentence; lettered eligibility A–I split under 400.
5. **Missing-fact bind:** after sibling harvest, bind in-scope official units for pass/flight/hotel (generic coverage) or flight/hotel only (scoped travel/lodging). Eligibility wants 21 + student/university + previously + employee. Students want 21 + B, not a yes/no.
6. **Conflict dates:** inject sentence quotes from **full evidence page / chunk.text** for unquoted conflict days; require the day number in the snippet; drop duplicate same-doc same-day clips. Both dates become claims with correct sources. Strict access needs the summary **and** a short supporting quote for Nov. 13 **and** November 14th.
7. Generator stays Bedrock/Nova Lite. No canned grant/venue/topic sentence. No claim-join primary. No excerpt dump. Suite unspecified and France/prior/dates paths unchanged. `parse_llm_json` still keeps a complete repaired last claim (`incomplete_last`).

#### Green-after (mock only)

| Live miss | Regression | Mock now |
| --- | --- | --- |
| grant_11 no Terms | `_NoTermsFirstRetriever` + registration nova | second retrieve; pass/flight/hotel bound |
| grant_02/14 split bullets | `_SplitBenefitsRetriever` + pass-only / hotel-only novas | missing-fact bind F+H; scoped F+H does not require pass |
| venue_02/04 fat sessions | `_FatChunkRetriever` + `_NoAgendaFirstRetriever` + empty/malformed JSON | “additional time/travel”; no invented minutes |
| access Nov14 unquoted | fat FAQ + `_Dec4NoiseNova` / `_ByWhenAccessNova` | lead 13+14; quotes Nov. 13 **and** November 14th; both docs cited |
| students / elig fat Terms | fat chunks + wrong-quote / empty novas | 21 + student/career (+ previously/employee on elig); no blanket yes; no “do not specify” |
| S3 ids empty page | `_S3DocRetriever` | quotes still verify |

Random mock Nova variants (empty, list, pass-only, malformed JSON, by-when) exercise the **deterministic** post-verifier. They do not dictate the user-facing sentence.

- **Verification:** `tests/integration/test_live_68dd830_recovery.py`, `tests/unit/test_doc_id.py`, plus existing pipeline siblings / venue / student / suite / flight-only. `pytest -q`: **143 passed**. evals: **25 passed**. Frontend tests: **20 passed**. `tsc --noEmit` clean. **Did not deploy. Did not merge PR #1. Does not claim live validated.**
- **Status:** Mock-resolved. Live `9f554ba` **observed:** venue/access/other pass; **grant still fail** (F16). Not production-complete.

### F16 — Live `9f554ba` grant retrieve/selection; venue/access/other held

- **Live identity:** exact code pin `9f554baa70b68d68fae54dd5a98c77e0cc36c009`. Journal `78cf246` is BUILD-LOG-only and was **not** deployed. Cold-first FAILURES/raw are authoritative; REPORT audit/generator-source sections may copy older diagnostics. Raw: `tests/fixtures/live_9f554ba/`. Generator stayed `llm:bedrock:amazon.nova-lite-v1:0`. Temperature 0; grant_14/16 returned valid JSON (not truncated calls).
- **Live matrix:** grant **13/16**, venue **4/4**, access **strict 4/4** (independent Nov. 13 + November 14th quotes), other **7/7**. Stress generic grants regex **5/10**. `production_valid=False`.
- **Keep:** dual-date access evidence, all venue paraphrases, elig age 21, hotel-room unspecified, France, prior. Do not weaken quote substring verify. Do not flood snippets or canned grant sentences.

#### Cold-first grant (red)

| Case | Live | Trace |
| --- | --- | --- |
| grant_11 **stable fail** | Summary: full conference pass + **re:Play-only add-on**. Claims: hotel **cancellation** policy; FAQ heading “Can I still stay…?”; registration pass required; re:Play add-on. **No Terms.** Passages: faqs-registration, faqs-hotels, alumni, faqs-about, know-before, abw-grant.md. Topic=`travel`. LLM grant-cover claims dropped; salvage bound FAQ units. Retry same cluster. | `_has_program_benefits` / `_best` mixed **across docs** (registration pass + hotels hotel, or pass+flight without hotel). Top-up query was synonym dump `pass flight hotel`, which Bedrock still ranks as FAQs. Question has **no ABW acronym**; marketing abw-grant.md “covers attendance” is not Program Benefits. Completeness treated hotel-only/pass+flight summaries as OK because “event” overlapped. |
| grant_14 **volatile** | Hotel only. Flight quote paraphrased `…city of the Event Location` vs source `…city of the Event ("Event Location")` — **correctly** not a substring. Terms slices **#1,#2,#7–#9** (no benefits #4). Retry PASS F+H. | Missing-fact bind cannot invent a bullet that was never retrieved. Completeness `travel` did not synonym `flight`, so a later flight claim would not force the summary. |
| grant_16 **volatile** | Pass+flight; hotel omitted from summary (`summary mentions hotel not present in any verified claim`). Terms #4–#6, #8–#9. Retry PASS P+F+H. | pass+flight counted as “has program benefits”, so no hotel top-up. |
| stress 4/8/10 | `no_support` | Distinctive paraphrase tokens (`someone`, `receives`, `inclusions`, `outline`, `components`) not in Terms; ratio < 0.34. |
| stress 3 | pass-only | Same selection hole as grant_16. |
| stress 6 | scorer regex miss `conference badge` | Human: badge ≡ pass; airfare+lodging+badge is complete. Do not fail the product on that regex. |

Students scorer `hard_yes_with_conditional`: summary “Yes, students can apply if they are preparing for a career in technology.” Claims include A (21) and B. Not a blanket yes, but age 21 was not in the **summary**. Elig names 21 + career/student + prior grant; “not affiliated with AWS” is a coarse gloss of E/F — do not fabricate a stricter categorical.

#### Change (`e360f05`)

1. **Coverage intent** (cover/include/pay/package/… **and** grant/abw/builders/funding), including “the grant” + re:Invent without the ABW acronym. Not an exact-phrase special case.
2. **Official same-doc benefit slots.** Registration pass + hotels-FAQ hotel is not Program Benefits. Generic coverage needs P+F+H in one official doc; scoped travel/lodging needs F+H only.
3. **Provenance top-up query:** `All Builders Welcome Grant Program Benefits roundtrip` plus missing slots — not FAQ-matching synonym soup.
4. **Splice prefers Terms/roundtrip** over faqs-* for coverage; topic forced to `grant`.
5. **Salvage/fill skip** question headings, cancellation, re:Play-only, “required to attend” FAQ lines. After verify, drop those units from coverage answers.
6. **Lexical support:** paraphrase-light tokens do not fail grant-coverage questions when Terms are present. Pizza still fails.
7. **Summary gate:** emit only if in-scope slots present in the LLM summary (choose the covering rewrite candidate; still LLM text, no claim-join). Student/elig summaries must include 21 when claims have 21. `badge` ≡ `pass` for markers. Travel↔flight synonym so scoped travel questions treat a flight claim as in-scope.
8. Verify still rejects paraphrased quotes. F15 access/venue/atomic/S3 remap kept.

#### Green-after (mock only)

| Live miss | Regression |
| --- | --- |
| grant_11 FAQ cluster / no ABW acronym | `_NoTermsFirstRetriever` + replay-FAQ nova; family of grant+re:Invent questions without “ABW”; no re:Play-only; P+F+H |
| grant_14 paraphrased flight | hotel-only nova with `Event Location` quote; bind source roundtrip; scoped summary F+H |
| grant_16 missing hotel | pass-only + fat Terms; hotel in claims and summary |
| stress no_support | inclusions/outline/components/receives/badge paraphrases + random nova mix |
| rewrite pass-only vs complete | two short_answer variants; covering candidate kept |

- **Verification:** `tests/integration/test_live_9f554ba_grant.py`; lexical paraphrases in `tests/unit/test_support.py`. `pytest -q`: **148 passed**. evals: **25 passed**. Frontend: **20 passed**. `tsc --noEmit` clean. **Did not deploy. Did not merge PR #1. Does not claim live validated.**
- **Status:** Mock-resolved. Live `e360f05` **executor-reported** (see snapshot); not locally re-inspected after environment replacement.

### F17 — Canned conflict lead was a complete primary answer; no-hardcoding is every question

- **Correction:** An earlier note treated the accessibility conflict lead as LLM prose. It was not. `conflict_lead_summary` (present.py) interpolated dates into a fixed sentence (`The official sources disagree: one says {a} and the other says {b}. Please confirm with AWS event support…`) plus a generic “neither overrides” fallback. `ask.py` replaced every unresolved-contradiction LLM summary with that string. The frontend `composePrimaryAnswer` duplicated the same interpolation. `ask.py` notes also composed a deadline + `awsreinvent-support@amazon.com` paragraph. **That template violated the owner rule even though it applied to one question and even though the dates were real retrieved facts.** Code may know generic dates as facts for verifying/repair; it must not compose the user-visible sentence.
- **Also wrong:** refusal copy always ended with “Here's what I can answer:” even when the following list was empty or the current question had no answer. Student/eligibility visible answers could omit age 21 while claims still had 21 (`last_ok` rewrite kept an unaccepted candidate).
- **Change:**
  1. Delete composing `conflict_lead_summary`. Keep `dates_from_conflict_records` / fact tokens for verify. Reject the retired templates if they reappear.
  2. Unresolved contradiction: keep an LLM summary only if `verify_conflict_summary` passes (both conflicting values present, each has a supporting quote, uncertainty/disagreement marked, not a dump, not the canned string, no silent winner). Otherwise rewrite via Nova `short_answer(conflict=True)` from verified claims. If both sides are still missing after salvage/injection, refuse honestly without picking a value. Unknown clash kinds escalate the same way. Do not require “neither overrides” unless an override is stored/verified.
  3. Notes are View-details status labels (`Unresolved contradiction · title · title`). No support-email paragraph in the primary or the note body. Frontend no longer interpolates dates; canned templates are hidden; conflict callout is not a second primary sentence.
  4. Refusal copy states inability; “Related questions I can try:” only when suggestions exist. No empty “Here's what I can answer:”.
  5. Rewrite must not publish a summary that omits age 21 when student/eligibility claims have 21. Scoped grant coverage stays LLM-written (no benefit-sentence assembler).
- **Aha:** A special-case primary that is “correct” for one FAQ still trains the product to answer from code. Validators must check *facts* (both values + sources), not accept a string template. Date extraction in the resolver is legitimate; expected written output in `present.py` is not.
- **Held (do not regress):** independent Nov. 13 + November 14th quotes; venue-time not an event-date clash; hotel-room unspecified refusal; off-topic pizza; reapplication; grant F16 retrieve/slot gates.
- **Verification:** `tests/unit/test_present.py` (paraphrases, money/age, reject canned/one-sided); pipeline onesided + conflict-prose + Dec4 noise; `frontend/lib/presentAnswer.test.ts`; eval `E3` no longer requires the word “disagree” or the template. `pytest -q`: **154 passed**. evals: **25 passed**. Frontend: **20 passed**. `tsc --noEmit` clean. **Did not deploy. Did not merge PR #1. Does not claim live validated.**
- **Status:** Mock-resolved. **Pending live** on a new deploy of `406af29674b2b98aa42f4f9d71d7e49767a626b0`. Do not treat `e360f05` live as F17.

### F18 — Live `008a222` / app `406af29` residual empties, onesided access, campus drift (local only)

- **Live evidence (immutable):** `/workspace/abw-deploy/live-008a222/` + `qa-evidence.zip`. Cold n31: grant **14/16**, venue **4/4**, access strict **4/4**, other **6/7**. Retry: grant_11 pass; grant_13 hotel miss; student1 empty. Stress n28: grants 11/11; access 2/5 onesided/empty; venue 2/4 campus→accessible-transport; student 1/2 missing 21; elig 1/2 empty; prior 0/1 empty. **production_valid: false.** Canned conflict warning is absent on this tip; failures differ.
- **Root causes (from raw traces, not score labels alone):**
  1. **Rewrite best-pick bug:** for non-coverage questions, `_summary_slot_count` ties at 0 so the first incomplete short_answer (missing age 21) stayed `best`; the later age-21 draft was discarded and `_age_21_required_missing` then nulled the summary → empty student/elig answers despite valid claims.
  2. **Verifier over-hard on framing:** `verify_summary` rejected question-echoed period words (`day` / `year`) and the framing noun `eligibility` even when quotes supported the facts → empty prior/elig/access paraphrases after rewrite.
  3. **`summary_covers_question` over-strict:** boilerplate subtraction left rare distinctive tokens (e.g. `tech` vs `technology`) so a complete age-21 student draft failed coverage and fed the empty path.
  4. **Access onesided under paraphrase:** “arrive” / “cutoff” / “last day” / “ASL” did not always slot as `accessibility_request_deadline`, so dual-date top-up/splice never ran and Nov 14 never entered claims.
  5. **Venue campus drift:** “campuses” / “getting across … campus” / “transit buffer” were weak duration signals; retrieval preferred accessible-transportation FAQs over the 30–45 / additional-time buffer evidence.
  6. **Undergrad paraphrase:** `undergrads`/`qualify` missed student EXPAND/lexical support → `no_support` refusal with empty passages.
  7. **Grant hotel omit (grant_13):** hotel named in LLM answer but not in verified claims; Bedrock Terms slices without the hotel bullet were not refilled before rewrite.
- **Change (general pipeline; no canned primary strings):**
  1. `_rewrite_from_verified_claims` ranks by age-21 ok → coverage slots ok → slot count; soft-accept coverage omissions for retry; never keep an age-21-missing draft over a later complete one; do not return null when a verify-ok rewrite exists.
  2. `verify_summary` allows period words echoed from the question (or present in claim text); summary question-echo leak uses `_SUMMARY_FACTISH` without framing `eligibility`; `omitted_claim_texts` covers a claim when any focus token (incl. quote) appears in the summary; add undergrad/tech/qualify synonyms.
  3. Broader accessibility deadline slot + pre-resolve splice of date-bearing hits; duration regex + EXPAND for campus/transit/across; student/undergrad/reapply intent top-up; lexical support for undergrad paraphrases when student evidence is present.
  4. One targeted Program Benefits retrieve when coverage slots still missing from claims after sibling/fill (hotel/flight/pass).
- **Aha:** A soft “omits verified facts” failure must not erase the only age-21-complete rewrite when slot-count ties at zero. Validators should reject invention, not conversational framing that the question already used.
- **Strictness correction (review):** Soft-accepting every `summary_covers_question` miss was a genuine regression — it published answers that ignored question-scoped supported constraints (e.g. eligibility employee exclusion) whenever the miss was not a grant slot. Restored **hard reject** on coverage miss (`_accept_rewrite` returns `(None, omitted)`). `omitted_claim_texts` again requires **distinctive signal facts** (not any shared tech/career token); coverage focus uses claim **text** (not fat quotes); apply/qualify scopes out barriers/meta; requirements asks keep employee/previous signals; weak marketing leftovers after boilerplate do not force omission. Unaccepted drafts never become `best`. Period-echo / eligibility framing / rewrite ageOk→slotsOk ranking / retrieval paraphrases preserved.
- **Limitations (honest):** Mock-green ≠ live Nova. Hard coverage still depends on salvage/LLM producing the right relevant claims; over-retrieved off-slot units are filtered for known noise (voucher/deferral/hotel-under-21) but not every possible neighbor. Live scores are not claimed.
- **Held:** no hardcoded grant/conflict/benefit sentences; LLM writes every substantive primary; hotel-room unspecified refusal; off-topic France/pizza; generic+scoped grant; dual independent accessibility quotes when both sides exist; F17 canned-template rejection.
- **Verification (local mock only):** `tests/integration/test_live_f18_pipeline.py` (+ hard-reject / emotional / F17-shape); unit period/eligibility/campus/undergrad + weak-tech + missing-employee cases. `pytest -q`: **177 passed**. evals: **25 passed**. Frontend tests: **20 passed** (`node --experimental-strip-types --test lib/*.test.ts`; package.json `npm test` still carries Node 24-incompatible `--experimental-default-type`). `tsc --noEmit` clean. No unrelated-project references. **Did not deploy. Did not change AWS. Did not merge or edit PRs. Cloud agent blocked by quota — local scratch only.**
- **Status (pre-deploy):** Mock-resolved. **Not production-valid.** Needs a separate live cold+stress on a future deploy of this patch. Parent owns commit/PR route.
- **Live result (2026-11-09, deploy `d55b08d`):** partially resolved, **not production-valid**. See F19 for the live failures and the live snapshot table for counts. Live-verified on this deploy: access paraphrases (stress 5/5, was 2/5), reapply (stress 1/1, was 0/1), grant_11 cold. **Not** resolved live: student/elig empties (worse), grant_13 hotel omission, campus venue drift.

### F19 — Live `d55b08d` (F18 deploy): hard coverage reject empties student/elig; hotel room and grant hotel still miss

- **Live evidence (immutable):** `/workspace/abw-deploy/live-d55b08d/` (`raw/`, `raw-retry1/`, `raw-stress/`, `REPORT.md`, `FAILURES.md/json`, `qa-evidence.zip`). Source 171/171 git blobs = remote `d55b08d`; Lambda app 22/22 pre-upload and 22/22 on the zip downloaded back from Lambda. CodeSha256 `lmZocNMpHw1oHbZr5vsEruEMC//0HlW6hn+YtSa+2SI=`; Amplify job 13.
- **Live failures (not resolved):**
  1. **Student/eligibility empty summary — regression.** Cold student 0/2 (F17 1/2), stress student 0/2, stress “What are the ABW eligibility requirements?” empty. Trace: both Nova `short_answer` drafts dropped with `summary omits verified facts that answer the question` (one also `omits age 21`), so `summary` is null. **Root cause:** F18's strictness correction made a coverage miss a *hard* reject with bounded retry. Student/eligibility claim sets carry 6–8 signal facts (21, career/student, barriers, not previously accepted, not AWS-affiliated); short drafts never satisfy all of them, and no accepted draft remains. Retry made student1 pass once, so the edge is nondeterministic.
  2. **Grant hotel omission (grant_13 cold+retry, stress “What are the ABW grant benefits?”).** First Nova attempt parsed as `repaired` JSON and bound only the pass and flight Terms bullets. The hotel bullet (`abw-terms.md`, “Hotel accommodations in Event Location…”) never became a claim, so the verifier correctly removed hotel from the summary. The F18 Program Benefits top-up did not refill hotel for these phrasings (likely the same slices come back, or the chunk boundary falls between the flight and hotel bullets).
  3. **Hotel room type.** Nova wrote “does not specify if you can choose your own room type”, but `verify_summary` rejects it (`summary negation is not in any verified claim`), so the user sees the fixed “documents I have don't specify that” refusal copy with `summary=null`. Under the all-LLM rule that is a failure (the F17 scorer counted it as a pass). Stress “suite instead of a standard room” refused at the support gate (`no_support`, no generator) — avoidable refusal; F17 passed this item.
  4. **Venue drift.** “Transit buffer between campuses” and “getting across the campus” still retrieve accessible-transportation FAQs; “time when walking between properties” bound the 10-minute seat-release FAQ. No invented minutes, but stress venue is 1/4 (F17 2/4). Cold venue 4/4 answers are generic (“allow additional time”) and do not state the documented 30–45 minutes.
- **Verified resolved live (this deploy):** access paraphrase stress 5/5 with both dates, an independent quote each, LLM conflict prose, no canned template, no winner; cold access 4/4 held. Reapply stress 1/1. Grant cold 15/16 (grant_11 fixed). Zero canned conflict templates, excerpt dumps, or empty “Here's what I can answer:” replies across 63 live calls.
- **Aha:**
  - A hard “must mention every verified fact” gate on a short LLM summary turns completeness into emptiness. The gate should check the facts the *question* scopes (for students: student eligibility + age 21 + the limited-number note), not every signal fact in the retrieved Terms.
  - When rejection leaves nothing, the next step should be another LLM rewrite with the rejection reason fed back, never null and never a fixed string.
  - A verifier that only accepts negations already present in a claim can never verify “the documents don't specify X”. Absence of evidence needs its own LLM path that is checked against the retrieved set.
  - Paraphrase fixes for one bucket (access) landed; the same release regressed another (student). Run the whole stress suite before calling a slot fix done.
- **Lessons:**
  - The F17 live runner and scorer were inline and lost; F19 saved them as `scripts/run_qa.py` / `scripts/score_qa.py` in the evidence folder. Keep the scorer with the evidence, or counts drift between releases.
  - The F17 Amplify job-12 static bundle had no `NEXT_PUBLIC_API_URL` inlined (the browser would call `localhost:8000`); earlier bundles had it. Job 13 rebuilt with it set. Verify the inlined API base in the static zip before upload.
  - Amplify-stored Basic Auth credential still returns 401 after job 13; not reset by the executor (operator action).
- **Status:** Live failures open. **production_valid: false.**

#### F19 offline-only fixes (local draft on `d55b08d`; not deployed, not live-validated)

- **Status: F19 offline-only.** Mock + Bedrock-replay resolved. **Not production-valid** until a fresh live cold+retry+stress run on a deploy of this patch. The F19 live failures above stay open until then.
- **Root causes confirmed against real Bedrock chunks** (read-only Retrieve, captured into `tests/fixtures/live_d55b08d/bedrock_retrieve.json`, bucket account id scrubbed). The deployed Lambda has no `kb/`, so `document_text()` is empty and verification sees only flattened chunk text (no newlines). Local `LocalRetriever` tests read full markdown, which is why F18 mock tests passed while live failed.
  1. **Grant hotel:** the inline-bullet unit pattern `[^;\n]*` ran from “- Hotel accommodations …” to the end of the flattened Terms chunk (>400 chars), so the hotel bullet was never a candidate unit for sibling/fill/top-up. The F18 Program Benefits top-up retrieved the right chunk; extraction lost the bullet. Slot presence also counted noise claims (re:Play pass, hotel-confirmation email) as “hotel/pass present”.
  2. **Student/eligibility empties:** coverage scope was every Terms claim sharing a word (cohort/reapply, reimbursement, forfeiture); synonyms missing (`undergraduates`, `affiliated`↔`affiliates`); only one rewrite after a coverage reject; 8-row cap could hide the age-21 claim.
  3. **Hotel room type:** a hardcoded `summary=None` + fixed refusal discarded the valid LLM draft (“…does not specify if you can choose your own room type”). The suite paraphrase failed `_lexical_support` (`suite`/`standard` not in hits) before the LLM ran.
  4. **Venue:** flattened markdown put the 30–45 minute sentence after an inline `### Plan your schedule` heading, and `_atomic_units` skipped any piece starting with `#`, so the sentence was never a unit. No gate required documented minutes; the duration top-up trigger was satisfied by the seat-release “ten minutes”.
- **Changes (general; the LLM still writes every answer):**
  - `ask._ATOMIC_INLINE` stops an inline item at `;`, newline, or “. ” + capital (keeps its own final period). Flattened-heading pieces ending in a sentence terminator keep the sentence (still a verbatim substring).
  - `generator.parse_llm_json`: escape inner unescaped quotes (`the Event ("Event Location")`) before json-repair; a truncated last claim is dropped only when it has neither text nor quote.
  - Benefit-slot presence counts only claims citing the benefit-list doc; when only slot facts are missing, fill scans that doc.
  - Coverage scope: a question naming a student group requires the student criterion, age 21, **and the documented restrictions** (own AWS employee/affiliation exclusion, previously-accepted exclusion) when they are among the verified claims; requirements questions skip post-award clauses (reimbursement, forfeit, leave the Program, reapply) **unless the question asks about them**. Synonyms added.
  - `_rewrite_from_verified_claims`: 4 bounded LLM attempts. Attempt 3 is a coverage repair that lists the omitted verified facts and the rejected draft (`short_answer(must_include=…, previous=…)`). Attempt 4 is the final repair: the closest invention-free draft plus exactly what it omitted (`final=True`); the LLM writes any caveat itself. Row cap 10 with must-include rows first. Invention rejects no longer end the loop. The coverage check stays a **hard** reject on every attempt; nothing that fails coverage is returned.
  - `verify_summary` rejects a clause saying the documents don't specify something that a verified claim states (live student1 draft “Age requirements are not specified for students” next to the age-21 claim).
  - Hotel room type: `_unspecified_llm_answer` accepts an LLM answer only through `verify_unspecified_summary` (needs an explicit “documents don't specify” clause; the rest may not assert a permission — “you can/may…”, “the grant allows/lets/permits/entitles…”, “is available/allowed”, “up to you”, “can be requested/upgraded” — or a negation absent from claims; the rest must pass `verify_summary`; the marker clause ends at “, but …” / “, and …”). Room questions are supported when lodging evidence is retrieved, so the suite question reaches the LLM.
  - Venue: `travel_minute_values` (travel context, not seat context); duration top-up fires when no top hit states travel minutes; `_duration_evidence_claims` binds official travel-minute units; a summary that omits documented minutes is rejected (`summary omits the documented travel minutes`). Minutes are never added by code.
  - Never empty, never code-written: if no LLM draft passes full coverage after the 4 bounded attempts, the answer is the normal LLM-mode refusal (`no_verified_claim`). There is no code-written partial/caveat note (an earlier F19 draft had a `summary_partial` note; removed in review as hardcoded text). Previously these returned claims under `summary: null`.
- **Aha:**
  - Mock tests on full local markdown hid a chunk-shape bug; replaying real Bedrock chunks (no `kb/`) reproduced grant_13 and the venue miss offline in seconds.
  - A coverage gate must scope to the question first; a repair prompt that names the missing facts is the bounded, LLM-written way out of a hard reject.
- **Tests:** `tests/integration/test_live_d55b08d_f19.py` (replays captured Bedrock chunks + verbatim live Nova drafts/claims; fakes state a fact only when the prompt shows that verified claim), `tests/unit/test_f19_units.py`, helper `tests/integration/live_replay.py`.
- **Replay pass/refusal counts (15 cases; `reports/replay-counts.json` outside the repo):** with a compliant Nova double on repair prompts: **14 answered, 1 refused** (the deliberate invented-suite-permission case, `unspecified`). With live drafts only and no compliant repair (Nova ignores the repair prompt): **5 answered, 10 refused** (4 student/elig + 5 venue `no_verified_claim`, + the deliberate one). The user counts refusals as failures, so live F19 outcome depends on Nova following the repair prompt.
- **Test double changes (disclosed):** `_StudentOmitsThenIncludesAgeNova`, `_StudentWrongQuoteNova`, `_VenueEmptyNova` now answer the F19 repair prompt like a compliant Nova (`live_replay.repair_answer`: keep the rejected draft, add each listed verified fact); their assertions are unchanged.
- **Test expectation changes (disclosed):** `test_variant_questions_do_not_hardcode_grant_sentence` and `test_stress_paraphrases_are_not_no_support`: with `_MalformedThenEmptyNova` (echoes a quote, never a verifiable answer) the old tip returned claims under an empty summary; F19 refuses with `no_verified_claim`. The tests now accept that refusal for that fake only and additionally require a non-empty summary whenever not refused.
- **Limitations:** replay fixtures freeze one Bedrock snapshot; if Nova ignores the repair prompt four times the answer is a refusal (counted as a failure). Repair answers built by keeping a draft and appending facts can read stiffly. Live scores are not claimed.
- **Verification (offline only):** `pytest -q` **213 passed**; evals **25 passed**; frontend **20 passed**; `tsc --noEmit` clean. **Did not commit, push, deploy, or touch AWS config/PRs.**


## Live snapshot (`d55b08d`) — F18 deploy, F19 baseline

Immutable reports under `/workspace/abw-deploy/live-d55b08d/`.

| Item | Value |
| --- | --- |
| Commit (code + docs) | `d55b08d8fed3a6edfcd06b0402392089a3516581` (parent `008a222`) |
| Source integrity | 171/171 git blobs vs remote tree; Lambda app 22/22 pre-upload and 22/22 downloaded |
| Lambda CodeSha256 | `lmZocNMpHw1oHbZr5vsEruEMC//0HlW6hn+YtSa+2SI=` (ET 2026-11-09T04:56:29-05:00); config/env unchanged |
| Amplify | job 13 SUCCEED; Basic Auth enabled; stored credential still 401 |
| Cold n31 | grant 15/16, venue 4/4, access strict 4/4, other 4/7 (student 0/2, hotel_room 0/1 strict) |
| Retry1 | student1 pass; grant_13, student2, hotel_room fail |
| Stress n28 | grant 10/11, access 5/5, venue 1/4, student 0/2, elig 1/2, hotel_room 0/1, prior 1/1, france 1/1, ctrl_dates 1/1 (20/28; F17 20/28) |
| production_valid | **false** |

## Live snapshot (`008a222` tip / app `406af29`) — F17 deploy, F18 baseline

Immutable reports under `/workspace/abw-deploy/live-008a222/`.

| Item | Value |
| --- | --- |
| Docs/journal tip | `008a222e58377f064a5b3f34387baab7f3cc3df8` |
| App code identity | `406af29674b2b98aa42f4f9d71d7e49767a626b0` |
| Source integrity | 170/170 git blobs; Lambda app 22/22; frontend source 22/22 |
| Lambda CodeSha256 | `1BGM8YKbqQp4Lhmo4i6f+tHYV+AlsVAUF9KJsvgRbUo=` (ET 2026-11-06T03:38:10-05:00) |
| Amplify | job 12 SUCCEED; Basic Auth credential drift (frontend 401) — parent owns |
| Cold n31 | grant 14/16, venue 4/4, access strict 4/4, other 6/7 |
| Stress n28 | access 2/5, venue 2/4, student 1/2, elig 1/2, prior 0/1; grants 11/11 |
| production_valid | **false** |

## Live snapshot (`e360f05`) — executor-reported; not locally inspected

Copied from the live executor after the assistant environment was replaced. Git copy: `tests/fixtures/live_e360f05/REPORT.md`. This is **not** a claim that this agent opened the raw JSON.

| Item | Reported value |
| --- | --- |
| Commit | `e360f0595be8cb9cd036f4175e7b7150fdfe39df` |
| Git blobs / Lambda app / frontend | 169/169, 22/22, 22/22 |
| Lambda CodeSha256 | `5YmHwC1l67F2x2uWEqIchnjltTn9UMvR90cG6q875bY=` |
| Amplify | job 11 succeeded; Basic Auth preserved |
| Cold n31 | grant **15/16**, venue **4/4**, access **strict 4/4**, other **7/7**; no quote >600; **not production-valid** |
| grant_02 | hotel omitted cold; retry recovered |
| Stress generic | **23/25**; all 3 expenses/pay paraphrases dropped hotel |
| Students | visible age 21 omitted despite claims (scorer also flawed) |
| Eligibility | coarse “not affiliated with AWS” — review, do not invent a stricter rule |

### F9 — Generator default / “answer only” UI

- **Observed:** Refresh/new chat showed Extractive; live inspect grepped `useState("llm")`. Response card mixed claims/citations with the answer; “0 docs” in Bedrock mode.
- **Change:** `DEFAULT_GENERATOR_MODE = "llm"`; persist only after explicit selector choice; POST `mode: llm`. Primary card is the summary; claims/trace behind View details. Health label does not show “0 docs” when using the knowledge base.
- **Verification:** Mock — `frontend/lib/generatorMode.test.ts`, `frontend/lib/presentAnswer.test.ts`. Live health on `7450b56`: `generator=llm:bedrock:amazon.nova-lite-v1:0`.
- **Status:** Mock-resolved; selector default live-observed as LLM on that deploy.

## Live snapshot (`ad4808f`) — format vs completeness

Parent live suite after deploying `ad4808f26dfee3e22b765cdf164cd88d0ee22bef` (grant n=20, venue n=5, accessibility n=4). Raw report: `tests/fixtures/live_ad4808/REPORT_2709.md`. Samples: `grant_03_752d.json`, `grant_08_9e40.json`, `grant_17_f271.json`. Older QA logs with Nov 29/Dec 4 deadline pairing are **pre-`ecfa`**.

| Suite | Format | Semantic notes |
| --- | --- | --- |
| Grant coverage | **20/20** format, **0** refused, **0** empty, **0** dumps | Incomplete recovered answers: grant_03 pass-only; grant_08 pass+flight (hotel lost); grant_17 pass-only (`package include`). Several other rows are full pass/flight/hotel LLM sentences. **Pending** completeness on the next deploy. |
| Venue travel time | **5/5**, clash Dec4/Nov30 **0/5** | LLM: additional travel time between properties. Format corrected vs `7450b56` 1/5 refusal. |
| Accessibility deadline | **4/4** | Nov. 13 and November 14th; no Dec 4; no Nov 29. Conflict lead unchanged. |

## Live snapshot (`ad4808f`) — independent 37-call suite (F11)

Not a re-run of `8d41fdf`. Report: `tests/fixtures/live_ad4808_qa/REPORT.md`. Combine with F10 only as “format looked fine on `ad4808f`; this suite is the semantic/binding follow-up.” Completeness on `8d41fdf` remains pending live.

| Group | n | Live on `ad4808f` | Mock on this branch |
| --- | --- | --- | --- |
| Grant exact | 20 | 17 pass, 3 hotel omit (repair/short_answer) | Repair keeps a complete last hotel claim; completeness still F10 |
| Venue exact | 3 | 3 pass (thin) | Unchanged |
| Venue paraphrases | 3 | 3 fail (dump / false a11y override) | Question-scoped date clash; no `####` dumps; E13 |
| Accessibility | 4 | 4 defect (dump, Nov 14 unquoted) | Both dates + sentence quotes + spans; conflict kept |
| “When is re:Invent 2026?” | 1 | refuse (year-as-count) | Answers Nov 30–Dec 4; E14 |
| Students / eligible / suite | 4 | 3 fail, 1 incomplete D. | Entailment + list expand; E11, E15 |
| France / prior | 2 | pass | Unchanged |
| **Total** | **37** | **22 / 4 defect / 11 fail** | Mock-resolved; **not production-valid** |

## Live snapshot (`30d420e`) — packaging confirmed, semantics not green

Deploy: Lambda 2026-11-06 02:24 EST, codeSha256 `9aB6c4bpqw3eSZtCMWMsdoIJNfSf5KxKfA3kf3l0Rm4=`, Amplify job 8 SUCCEED, Basic Auth true, noauth 401. **115/115 git blobs + 22/22 Lambda app files** match `30d420eb9700b4223ce3882f9871c3386ae58870`. Report: `tests/fixtures/live_30d420e/REPORT.md`. Failures: `tests/fixtures/live_30d420e/FAILURES.md`.

| Group | Live on `30d420e` | How to read it |
| --- | --- | --- |
| Packaging | **PASS** | First blob-proven deploy. Health SHA = git SHA = zip. |
| Grant | **13/16** | 11 registration/session refuse; 13 no_support; 16 pass-only short_answer. 06/14 scoped F+H PASS. |
| Venue | **2/4** | False session conflict gone. 02/04 refuse despite “Allow additional time”. |
| Accessibility | **strict 0/4** (PWD 2) | 01/03 Nov14 unquoted. 02 empty (question-echo + no slot). 04 Nov13-only CART. |
| Other | **4/7** | hotel_room unspecified PASS. students refuse. elig missing 21. dates/france/prior PASS. |

## Live snapshot (`257e811` zip-stamp, disputed integrity) — production, not complete

Deploy: Lambda 2026-11-06 01:57 EST, codeSha256 `l+TZp+y1Pr4HieXevk53KM7C/9vRFM4DDt0+w+dr1ew=`, Amplify job 7 SUCCEED, Basic Auth true, noauth 401. Health git_sha equals the stamp, **not** the packed `generator.py` blob. Report: `tests/fixtures/live_257e811/REPORT.md`. Scorer-corrected (scoped F+H asks; access incomplete evidence ≠ strict pass; hotel_room broad refusal ≠ pass).

| Group | Live on stamped `257e811` | How to read it |
| --- | --- | --- |
| Grant | **9/16** | 02/08 last-claim drop; 04/07/09/11/13 entailment refuse. 06/14 scoped F+H correctly PASS. |
| Venue | **2/4** | 02 false sessions-minutes conflict; 04 refuse. |
| Accessibility | **strict 0/4** (PWD 2) | 01/03 both dates, Nov14 unquoted. 02 empty. 04 refuse. |
| Dates / suite / students / elig | pass / broad refuse FAIL / refuse / missing age 21 | Student refusal ≠ pass. Do not invent yes. Elig quotes >600. |
| France / prior | pass / pass | Off-topic / reapply. |

## Live snapshot (`8d41fdf`) — production, not complete

Deploy: Lambda 2026-11-06 01:09:58 EST, codeSha256 `8Hpf+OjglYVaNQt5W28+YwNzLtvo2E6QzoTMUMHovxI=`, Amplify job 6 SUCCEED, Basic Auth true, noauth 401. Report: `tests/fixtures/live_8d41fdf/REPORT.md`. Combine with `ad4808f` format batch as “format was cleaner on ad4808; 8d41 completeness did not make grant green.”

| Group | Live on `8d41fdf` | How to read it |
| --- | --- | --- |
| Grant | **11/20** | 9 fail: 03/06/10 pass-only; 13/18/20 no hotel; 11/16 **refused** (fail); 17 dump quote. Regression vs ad4808 17/20 format. |
| Venue | **2/5** | Exact pass thin. Paraphrases 3 fail (false a11y conflict / dump). |
| Accessibility | **4/4** defect | Both dates kept. Dump; Nov 14 unquoted. Not live-confirmed-fixed for evidence. |
| Dates / suite / students / elig | refuse / unsupported neg / refuse / E–F only | Student refusal ≠ pass. Elig not full A–D. Year rule still refuses. |
| France / prior / incapacity | pass / pass / refuse | Incapacity: no policy in docs, refuse OK. |

## Live snapshot (`7450b56`) — historical

| Suite | Result | Notes |
| --- | --- | --- |
| Grant coverage | 16/20 pass, 3 empty summary, 1 refusal | No dumps. |
| Venue travel time | 4/5 pass, 1 refusal | Clash Dec4/Nov30 not reproduced. |
| Accessibility deadline | 4/4 | Nov. 13 and November 14th. |

**Not claimed:** production-valid under Nova variation. Re-run after any later commit.


### F20 — Account id in chat API document ids

- **Observed:** Every `/api/chat` response included `claims[].citation.doc_id`, `claims[].citations[].doc_id` and `passages[].id` values that were full `s3://` URIs of the Knowledge Base bucket. The bucket name includes the 12-digit AWS account id, so anyone who could call the API could read that number from the raw JSON. The same fields were persisted on conversation turns and returned by `GET /api/chat/{id}`. `source_url` also fell back to the S3 URI when metadata had no HTTP URL.
- **Root cause:** `BedrockRetriever` copied Bedrock `location.s3Location.uri` (and metadata fallbacks) straight into `Passage.doc_id` and `Passage.id`. Citations, notes, dropped rows, and passage traces reused those values unchanged.
- **Change:** `public_doc_ref()` is the single mapping: `s3://<bucket>/kb/official/2026/abw-terms.md#4` becomes `kb/official/2026/abw-terms.md#4`. It is applied when Bedrock results become `Passage` objects, so verifier, evidence union, and dedupe all see the new ids. `canonical_doc_id` already maps that public form onto local ids, so lookups keep working. S3 URIs are never used as `source_url`. `scrub_s3_uris()` is a safety net on `ask()` output and on `GET /api/chat/{id}` so older stored turns do not leak the bucket name; an S3 value in `source_url` is dropped rather than turned into a non-URL key.
- **Verification:** Mock — `tests/unit/test_public_doc_refs.py` (mapping, Bedrock retrieve, a full `/api/chat` response walk including `dropped[]` / `notes[]` / traces, stored-turn replay, advisor list walk). Existing `pytest` suite and frontend tests. Frontend `CitationChip` and `presentAnswer` display title, section, and `source_url` and treat `doc_id` as an opaque string; they do not depend on the `s3://` form (`conflictDocIds` coverage of the `kb/` key).
- **Status:** Mock-resolved. Pending live: after deploy, a staging `/api/chat` response must contain no `s3://` and no 12-digit account id.

## Infrastructure — protection follow-up (PR #5 + `fix/followup-protection-perms`)

Infra/pipeline work, not an answer-quality failure. Account ids, role ARNs and the state bucket name are intentionally left out of this journal.

### What PR #5 did (merged `e6fd334`, Nov 12 2026 11:46 PM ET)

- DynamoDB deletion protection and `prevent_destroy` on the 4 tables; S3 KB bucket versioning; Bedrock data source `RETAIN`; `kb_force_destroy = false` in staging.
- `scripts/package_lambda.sh` works when the app sits in a subfolder (needed for `community-compass/abw-connect/`), with `tests/unit/test_package_tree.py`.
- **Verified:** Deploy staging on `e6fd334` succeeded; tables, bucket versioning and the KB keep-data setting read back as protected (read-only checks).
- **Pending:** prod has not been promoted since, so prod is still unprotected until Promote production runs.

### Issues found while reviewing it

1. **Bootstrap edit started from the wrong `main.tf`.** The repo's `infra/bootstrap/github-oidc/main.tf` lacked the permissions fix already applied in AWS (`apigateway:TagResource/UntagResource` on both deploy roles, tag-only `amplify:TagResource`). Any bootstrap apply from the repo copy would strip them and break prod promotes again. Nothing was applied.
2. **Wrong repo in the drafted trust.** The drafted trust named the personal fork (`DotBion/community-compass`) instead of the team repo `Afro-Adventurer-LLC/community-compass`; the team repo's workflows would have received no AWS access.
3. **Point-in-time recovery is off on every table.** Deliberately left off for cost: deletion protection + `prevent_destroy` + S3 versioning are the kept safeguards. Revisit if staging/prod data becomes business-critical.
4. **`ci-checks.yml` typo** `|| truetail -n 80 …` ran a non-existent command whenever the plan grep matched nothing, failing the summary step.
5. `infra/bedrock_kb.tf` had lost its trailing newline.

### Fixes in this PR

- `infra/bootstrap/github-oidc/main.tf` now equals the permfix version applied in AWS.
- New variable `additional_github_repos` (list of `{repo, owner_id, repo_id}`, default `[]`, validated): adds immutable-subject trust (`repo:<owner>@<owner_id>/<name>@<repo_id>:<suffix>`) to the plan, staging and prod roles. Legacy name-only subjects are not added for extra repos.
- `ci-checks.yml`: `grep … || true`, then a separate `tail -n 80`.
- Trailing newline restored in `bedrock_kb.tf`.
- Not changed: the prod role description still says "(required reviewers)" — editing it is an in-place role update, so it is left for the next intentional bootstrap apply to keep the repo == AWS ("No changes") today.

### Verification (read-only; nothing applied)

- Bootstrap state: local copy and the bucket copy `bootstrap/github-oidc/terraform.tfstate` are byte-identical (serial 19). Plans ran on a scratch copy with `-lock=false`; the copy's md5 was unchanged afterwards and copies were deleted.
- `terraform plan` (bootstrap, default `additional_github_repos = []`): **No changes.** Repo now matches AWS.
- `terraform plan` with `Afro-Adventurer-LLC/community-compass` (owner id 289180184, repo id 1441080324): **0 to add, 3 to change, 0 to destroy** — `aws_iam_role.plan`, `aws_iam_role.deploy["staging"]`, `aws_iam_role.deploy["prod"]`, each only one added trust subject (`:pull_request`, `:environment:staging`, `:environment:production`). No permission policy changes.
- `pytest -q`: 213 passed (mock). `actionlint` 1.7.12: clean. `terraform fmt -check -recursive infra`: clean.
- **Pending:** the team-repo trust is not applied; it needs a deliberate bootstrap apply with the team repo in `additional_github_repos` (from this `main.tf`, never an older copy). Prod promote still pending.

### Lessons

- Before any bootstrap apply, run a plan with the default variables and require **No changes**; any removal of a permission means the wrong `main.tf`.
- Check the GitHub owner/name and numeric ids of the repo being trusted against the repo that will actually run the workflows (not a fork).
- Keep the bootstrap code in Git in lockstep with what is applied in AWS; out-of-band fixes must land in a PR the same day.

## Staging frontend → Builder Compass (`feat/builder-compass-staging`)

Hosting change, not an answer-quality failure. No hostnames, API ids or account ids are recorded here.

### Why

The team wants one shared site to build on (feedback, unanswered questions, advisor view) instead of separate mockups. Decision (Nov 13 2026): **replace the staging frontend with Builder Compass** (the session planner from the team repo with the ABW chat built in). Prod and the hand-built live app stay on their current frontends.

### How staging's frontend was deployed before this change

- `infra/amplify.tf`: a repository-less Amplify app (`<prefix>-frontend`, branch `main`) with two SPA rules copied from live (`/<*>` 404-200 and an extensionless-path 200 rewrite, both to `/index.html`).
- `deploy-env.yml`: after `terraform apply`, it read `api_endpoint`/`amplify_app_id`/`frontend_url`, built `frontend/` with `NEXT_PUBLIC_API_URL=<api_endpoint>`, zipped `frontend/out` and uploaded it with `infra/scripts/deploy_frontend.sh` (create-deployment → PUT zip → start-deployment → poll). The same steps run for prod on promote.

### Issues found while planning it

1. **The SPA rules would break Builder Compass.** The 200 rewrite sends every extensionless path to `/index.html`, so `/ask`, `/advisor`, `/session/<id>` would all render the home page. A multi-page static export needs different rules — and the Amplify app resource is shared by staging and prod, so the rules must be per environment.
2. **The POC hardcoded the staging API URL** in `next.config.mjs` (dev proxy), `.env.production` and as a fallback in `services/abwApi.ts`.
3. **Amplify clean URLs:** a `name.html` export is not served at `/name`; a folder `name/index.html` is (and `/name` redirects to `/name/`). A catch-all `/<*>` 404 rule is reported to stop that automatic redirect, so none is added.
4. `/report → /notes` was a Next redirect, which a static export cannot run.

### Changes

- `builder-compass/`: the team's Builder Compass plus the ABW chat (`app/ask`, `app/advisor`, `components/abw/*`, `lib/abw/*`, `services/abwApi.ts`, sidebar entries, "Ask ABW about this session", "Ask ABW instead" on the plan page).
  - `next.config.mjs`: static export with `trailingSlash: true` (every page is `<route>/index.html`); dev-only `/report` redirect and an `/abw-api/*` proxy to `ABW_API_PROXY_TARGET` (unset = no proxy).
  - `services/abwApi.ts`: API base only from `NEXT_PUBLIC_ABW_API_BASE`; no URL in code. `scripts/check-build-env.mjs` makes `npm run build` fail without an absolute URL.
  - `.env.development` (`/abw-api`, no hostname), `.env.example`; the POC `.env.production` is not committed.
  - `npm test`: the frontend's `presentAnswer`/`generatorMode` tests ported to `lib/abw/` (21 tests); `**/*.test.ts` excluded from `tsc` like `frontend/`.
- Terraform: new `frontend_app` variable (`frontend` default | `builder-compass`, validated) and output. `amplify.tf` picks the rewrite rules from `local.amplify_custom_rules[var.frontend_app]` with a `dynamic "custom_rule"`; the `frontend` set is the old two rules, byte-for-byte and in order, so prod plans no Amplify change. The `builder-compass` set has only `/report` and `/report/` → `/notes/` (301). `staging.tfvars`: `frontend_app = "builder-compass"`; `prod.tfvars`: `frontend_app = "frontend"` (explicit).
- `deploy-env.yml`: reads `frontend_app` from the Terraform output, builds that folder (both `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_ABW_API_BASE` are set to the environment's API), checks `out/ask/index.html` and `out/advisor/index.html` for Builder Compass, zips to the workspace root as before. Smoke test also fetches `/ask/ /advisor/ /catalog/ /notes/` (following redirects) for Builder Compass.
- `smoke_test.sh`: optional page paths after the SHA (step 5/5); no paths = old behavior.
- `ci-checks.yml`: new job "Builder Compass tests and static build" (npm ci, test, typecheck, lint, build, every page exported incl. >1000 session pages, no `execute-api.`/`amplifyapp.com` hostname committed). `deploy-staging.yml` also triggers on `builder-compass/**`.
- No IAM change: the staging deploy role already has `amplify:*` on the stack's apps (rules change through `UpdateApp`). No PITR, no change to deletion protection or `prevent_destroy`.

### Verification (local; nothing deployed, nothing applied)

- `builder-compass`: `npm ci`; `npm test` 21/21 (Node 22); `tsc` clean; `next lint` clean; `npm run build` exports 2,354 pages (2,343 session pages) to `out/` with `ask/index.html`, `advisor/index.html`; build without the env var fails with the intended message. Export ≈145 MB, zip ≈31 MB.
- Local serve of the export (API base pointed at a local proxy to staging): `/ask` → 301 `/ask/`, `/ask/ /advisor/ /catalog/ /session/ACT001/` 200; `/ask/?q=What does the ABW grant cover?` rendered an LLM answer (pass, flight, hotel) in the Builder Compass shell.
- Terraform 1.17.1 `fmt -check -recursive` and `validate`: clean. The rule map evaluated in isolation: `frontend` = the two old rules exactly; `builder-compass` = the two 301s.
- `pytest -q` 220 passed; mock evals 25/25; `frontend/` tests 21/21, lint, static build OK. `actionlint` 1.7.12 and `shellcheck infra/scripts/*.sh`: clean.
- **Pending (after merge):** the Deploy staging run (plan should show only the Amplify app's rules and the Lambda code hash changing), then open `/ask/`, `/advisor/`, `/report` (→ `/notes/`) and `/ask` (→ `/ask/`) on staging.

### Risks / follow-ups

- Staging is shared with the team repo's pipeline. Until the team repo has the same change, a team-repo merge redeploys the old frontend and SPA rules to staging (and the next private merge flips it back).
- Unknown paths on staging now get Amplify's default 404 instead of the home page.
- Prod is unchanged until someone sets `frontend_app = "builder-compass"` in `prod.tfvars` and promotes.

## Regression map

| Concern | Tests / evals |
| --- | --- |
| Quote / punctuation / snap / spliced list | `tests/unit/test_verify.py` (live `[P1]` + curly; grant_03 spliced flight; list-bullet expand; pass-only quote cannot verify a flight claim) |
| Nested repaired source / title / URL / doc id | `tests/unit/test_source_recovery.py`, `test_bind_claim_source_recovers_url_and_doc_id`, `test_title_source_does_not_discard_the_whole_llm_attempt` |
| Empty LLM answer / dump → rewrite from claims | `test_empty_llm_answer_recovers_short_summary_from_verified_quotes`, `test_llm_passage_dump_is_not_used_as_primary_answer`, `test_rewrite_recovers_when_first_turn_keeps_only_first_claim` |
| Live ad4808 partial coverage | `test_live_grant03_partial_quotes_keep_complete_llm_answer`, `test_live_ad4808_fixture_quotes_now_verify` |
| Question-scoped completeness (no forced hotel) | `test_flight_only_intent_does_not_force_hotel_into_answer`, `test_summary_completeness_keeps_all_in_scope_claims` |
| Unsupported invented facts | `test_rewrite_does_not_accept_unsupported_invented_facts`, `test_flight_claim_with_pass_only_quote_is_not_verified` |
| Typed grant questions (count) | `test_typed_grant_questions_are_supported_without_blank_or_dump` |
| Venue title `bad_source` every retry | `test_venue_bad_source_every_retry_still_answers` |
| Grant paraphrase support vs pizza | `tests/unit/test_support.py`, `test_natural_grant_wording_is_not_no_support`, `test_pizza_question_is_not_answered_from_grant_terms` |
| No excerpt dump / no canned grant line | `tests/integration/test_pipeline.py` (timeout, empty claims, dump answer, extractive summary), `frontend/lib/presentAnswer.test.ts` |
| Accessibility both dates, not Dec 4 / Nov 29 | `tests/unit/test_present.py`, `test_conflict_lead_uses_faq_nov_14_not_agenda_december_4`, `tests/api/test_health_chat.py`, eval `E3` |
| LLM conflict prose, not canned lead (F17) | `test_llm_conflict_prose_is_kept_and_is_not_a_template`, `test_llm_onesided_deadline_summary_is_replaced_with_both_dates`, `verify_conflict_summary` paraphrases/money/age |
| Student/elig visible age 21 (F17) | `test_student_claim_not_entailed_by_application_period_is_dropped`, `test_fat_chunk_*`, eval `E16` |
| No empty “Here's what I can answer:” (F17) | `tests/unit/test_rewrite_smalltalk.py` |
| Rewrite keep age-21 / elig / reapply / access arrive / campus buffer (F18) | `tests/integration/test_live_f18_pipeline.py`; `test_summary_allows_question_echoed_period_*`; `test_campus_and_transit_paraphrases_*`; `test_undergrad_qualify_paraphrase_is_supported` |
| Venue-time not a week-date conflict | `tests/unit/test_resolver.py`, `test_venue_time_*`, eval `E6` |
| Year token vs date snippet (F11) | `test_event_year_*`, `test_when_is_reinvent_does_not_refuse_on_year_token`, eval `E14` |
| Question-scoped a11y clash vs travel (F11) | `test_venue_paraphrases_*`, eval `E13` |
| Sentence/list evidence not dumps (F11) | `test_clip_quote_*`, `test_accessibility_deadline_still_leads_with_both_dates` |
| Entailment students/suite; eligibility A–D (F11) | `test_student_*`, `test_hotel_suite_*`, `test_who_is_eligible_*`, `test_eligibility_d_*`, eval `E11` `E15` |
| Repair must not drop a complete last claim (F11) | `test_parse_llm_json_repair_does_not_drop_complete_last_claim` |
| Empty LLM claims salvage short units (F12) | `test_llm_empty_claims_refuses_instead_of_dumping_terms` (no dump, no hard refuse); timeout still refuses |
| Health git_sha (F12) | `test_health_reports_git_sha_from_env`, `frontend/lib/presentAnswer.test.ts` |
| Students grounded vs false-yes (F12) | eval `E16-students`; `test_student_claim_not_entailed_by_application_period_is_dropped` |
| Pack from git + manifest (F13) | `tests/unit/test_package_tree.py`; `scripts/package_lambda.sh` (`git archive`, hash-object, fail on drift) |
| Repair must not drop a complete last claim (F13 confirm) | `test_parse_llm_json_still_keeps_complete_repaired_last_claim` — do not revive `endswith("}")` cut |
| Question-echo entailment vs FACTISH (F13) | `test_attendees_question_echo_does_not_drop_benefits_claim`, `test_package_question_echo_does_not_drop_benefits_claim`; suite/student negatives still fail |
| Unslotted session minutes ≠ travel buffer (F13) | `test_unslotted_session_minutes_do_not_conflict_with_travel_buffer` |
| Live `d55b08d` replay: flattened benefits/heading units, student scope + coverage repair, room-type unspecified LLM answer, venue minutes (F19, offline-only) | `tests/integration/test_live_d55b08d_f19.py`, `tests/unit/test_f19_units.py`, `tests/fixtures/live_d55b08d/` |
| Hotel room unspecified (F13) | `test_hotel_suite_unsupported_negative_is_not_published` (refused + don't specify) |
| Eligibility list ≤600 with age 21 (F13) | `test_who_is_eligible_*`, `test_eligibility_d_quote_expands_to_earlier_list_items` |
| Empty-claim salvage binds benefits bullets (F13) | `test_llm_empty_claims_refuses_instead_of_dumping_terms` (pass+flight+hotel, no dump) |
| Sibling list harvest (F14) | `test_pass_only_claim_recovers_sibling_flight_and_hotel`; pass-only quote still cannot verify a flight claim |
| Grant retrieve/support (F14) | `test_registration_session_claims_fall_back_to_program_benefits`; `test_summarize_coverage_is_not_no_support` |
| Venue buffer salvage (F14) | `test_venue_buffer_empty_llm_claims_bind_additional_time` |
| FAQ November 14th quote (F14) | `test_clip_keeps_november_14_after_accessibility_service_list`; `test_accessibility_accommodation_submitted_keeps_both_dates` |
| Live `68dd830` S3 ids / fat units / no-Terms-first (F15) | `tests/unit/test_doc_id.py`; `tests/integration/test_live_68dd830_recovery.py` (S3 wrap, fat eligibility/students, split benefits, registration top-up, access both-date quotes, venue no-agenda salvage, malformed/list/by-when novas) |
| Live `9f554ba` grant FAQ cluster / slot completeness (F16) | `tests/integration/test_live_9f554ba_grant.py`; `test_natural_grant_paraphrases_are_supported` (inclusions/outline/components/badge) |
| Summary question-echo (F14) | `test_summary_question_echo_accommodation_is_not_a_leak`; student leak still fails |
| Students 21 + B, not invented yes/no (F14) | `test_student_claim_not_entailed_by_application_period_is_dropped` (21 + student; no “do not specify”) |
| Grant coverage semantics (mock extractive claims) | eval `E2` in `evals/questions.json` |
| Multi-turn / history not evidence | `evals/chat_cases.json`, `tests/test_evals.py` |
| LLM default | `frontend/lib/generatorMode.ts`, `frontend/lib/generatorMode.test.ts` |
| AWS knobs (no secrets) | `docs/AWS_DEPLOY.md` |
| Account id / `s3://` doc ids in API responses (F20) | `tests/unit/test_public_doc_refs.py`; frontend `conflictDocIds` bucket-relative key |
| Staging hosts Builder Compass; prod keeps `frontend/` (per-env `frontend_app`) | CI job "Builder Compass tests and static build"; `builder-compass/lib/abw/*.test.ts`; `infra/amplify.tf` `local.amplify_custom_rules` (`frontend` set must stay identical) |
| Sidecar size | `tests/unit/test_kb_sidecars.py`, `scripts/slim_kb_metadata.py` |

Run: `pytest -q` and `PYTHONPATH=backend python -m evals.run_evals` (mock). Live: repeated API trials on the deployed commit, not a single screenshot.

## Do not repeat

- Extractive or “all retrieved units” as the visible answer.
- A special-case string for “what does the grant cover?”.
- A fixed conflict-lead sentence interpolating dates, or a generic “neither overrides” fallback, as the primary answer — even for one question.
- Building the primary sentence by concatenating verified claims in the UI.
- Treating every date in the retrieved set as a conflict for the current question.
- Calling mock-green “production-valid” without a fresh live batch on that commit.
- Counting a source-backed refusal as a pass when the documents do answer (students, grant_11/16).
- Treating `/api/health` `git_sha` as proof the Lambda zip matched that git tree.

`docs/HLD.md` still mentions extractive timeout fallback; that path was removed for LLM mode in `7450b56`. Prefer this journal + `ask.py` / `generator.py` over that HLD line until the HLD is updated.
