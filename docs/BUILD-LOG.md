# ABW Connect engineering journal

Failure log for the source-backed chat path: retrieve → support → resolve → generate → verify → present. Unit/eval results are mock (no AWS). Live Bedrock/Nova results are separate and must not be inferred from mocks.

**Current branch head at time of this note:** `8d41fdf` (PR #1). Code fix for live `ad4808f` incomplete recoveries. Docs-only `31a2392` is not a code fix. **Not production-valid.**

How to read status:

| Status | Meaning |
| --- | --- |
| Mock-resolved | Regression exists; `pytest` / evals green |
| Live-observed | Seen on AWS with the named commit |
| Live-confirmed-fixed | Repeated live run after the fix did not reproduce |
| Pending live | Fix in tree or remaining gap; not proven on current deploy |

Do not treat a mock pass as production-valid under Nova variation.

## Invariants (source-binding lessons)

1. **The LLM writes the user-facing answer.** Retrieval and the verifier are rails. Do not invent a canonical grant sentence, a coverage formatter, or a join of claim texts as the primary reply.
2. **Never use retrieved excerpts as the primary answer or as LLM-failure fallback.** Long Terms/legal dumps were an explicit product failure. Evidence belongs in View details.
3. **If there is no short verified LLM `answer` after bounded retries, refuse or show an unavailable label.** Salvaging with extractive concatenation made the product worse than a refusal.
4. **Verify quotes against stored/retrieved text; snap punctuation and optional connectives; do not snap altered wording, numbers, or dates.**
5. **Conflict presentation is question-scoped.** Genuine accessibility deadline disagreement (Nov. 13 vs November 14th) is an approved both-values lead. Unrelated agenda week dates are not a conflict answer to a travel-time question.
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
- **Status:** Mock-resolved. Pending live on a deploy of **this** commit. Do not treat `ad4808f` as semantically complete.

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

## Live snapshot (`7450b56`) — historical

| Suite | Result | Notes |
| --- | --- | --- |
| Grant coverage | 16/20 pass, 3 empty summary, 1 refusal | No dumps. |
| Venue travel time | 4/5 pass, 1 refusal | Clash Dec4/Nov30 not reproduced. |
| Accessibility deadline | 4/4 | Nov. 13 and November 14th. |

**Not claimed:** production-valid under Nova variation. Re-run after any later commit.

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
| Venue-time not a week-date conflict | `tests/unit/test_resolver.py`, `test_venue_time_*`, eval `E6` |
| Grant coverage semantics (mock extractive claims) | eval `E2` in `evals/questions.json` |
| Multi-turn / history not evidence | `evals/chat_cases.json`, `tests/test_evals.py` |
| LLM default | `frontend/lib/generatorMode.ts`, `frontend/lib/generatorMode.test.ts` |
| AWS knobs (no secrets) | `docs/AWS_DEPLOY.md` |
| Sidecar size | `tests/unit/test_kb_sidecars.py`, `scripts/slim_kb_metadata.py` |

Run: `pytest -q` and `PYTHONPATH=backend python -m evals.run_evals` (mock). Live: repeated API trials on the deployed commit, not a single screenshot.

## Do not repeat

- Extractive or “all retrieved units” as the visible answer.
- A special-case string for “what does the grant cover?”.
- Building the primary sentence by concatenating verified claims in the UI.
- Treating every date in the retrieved set as a conflict for the current question.
- Calling mock-green “production-valid” without a fresh live batch on that commit.

`docs/HLD.md` still mentions extractive timeout fallback; that path was removed for LLM mode in `7450b56`. Prefer this journal + `ask.py` / `generator.py` over that HLD line until the HLD is updated.
