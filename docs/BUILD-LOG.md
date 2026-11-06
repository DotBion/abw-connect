# ABW Connect engineering journal

Failure log for the source-backed chat path: retrieve → support → resolve → generate → verify → present. Unit/eval results are mock (no AWS). Live Bedrock/Nova results are separate and must not be inferred from mocks.

**Current branch head at time of this note:** `7450b56` (PR #1). Redeploy and re-run live suites after later commits.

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

- **Observed:** On-topic grant questions refused with “couldn’t find this in the documents” when Bedrock scores are 0–1 but mock `ABW_MIN_SCORE` default is 1.5. Natural paraphrases can also fail `_lexical_support` even with retrieved Terms chunks.
- **Root cause:** One numeric floor was used for lexical BM25 and Bedrock Retrieve. Distinctive-token coverage is strict on wording.
- **Change:** Deployed Lambda uses `ABW_MIN_SCORE=0.25` and `ABW_OFF_TOPIC_SCORE=0.15` (Bedrock 0–1). Local mock defaults unchanged. Documented in `docs/AWS_DEPLOY.md`. Lexical support remains; do not weaken it into always-supported.
- **Verification:** Deploy config documented, not unit-tested against Bedrock. Live at `7450b56`: grant **1/20** refusal (`grant_17`); cause not distinguished in the summary report (`no_support` vs no verified LLM claims). **Pending** raw classification.
- **Status:** Partially addressed. Pending live.

### F8 — Short LLM answer missing while claims exist

- **Observed (live `7450b56`, grant 20 runs):** 16/20 short summaries (model wording varies; not a single canned line). **3/20 `empty_summary`** (`grant_03`, `grant_08`, `grant_12`) — verified claims possible, primary blank. **1/20 refusal** (`grant_17`). Venue **1/5 refusal** (`venue_04`) with `outcome=compatible` (not a date clash).
- **Root cause (partial):** After dump fallback was removed, Nova sometimes returns usable claims without a short `answer`, or the `answer` fails dump/verify checks. UI correctly does not concatenate claims. Bounded retries do not always recover a sentence.
- **Change:** None after `7450b56` in this journal entry. Do not “fix” by restoring excerpt dump or a special-case grant formatter.
- **Verification:** Live-observed on `7450b56`. Mock dump/empty paths refuse or leave summary empty by design (`test_llm_passage_dump_is_not_used_as_primary_answer`).
- **Status:** Pending live. Highest remaining product gap on grant/venue.

### F9 — Generator default / “answer only” UI

- **Observed:** Refresh/new chat showed Extractive; live inspect grepped `useState("llm")`. Response card mixed claims/citations with the answer; “0 docs” in Bedrock mode.
- **Change:** `DEFAULT_GENERATOR_MODE = "llm"`; persist only after explicit selector choice; POST `mode: llm`. Primary card is the summary; claims/trace behind View details. Health label does not show “0 docs” when using the knowledge base.
- **Verification:** Mock — `frontend/lib/generatorMode.test.ts`, `frontend/lib/presentAnswer.test.ts`. Live health on `7450b56`: `generator=llm:bedrock:amazon.nova-lite-v1:0`.
- **Status:** Mock-resolved; selector default live-observed as LLM on that deploy.

## Live snapshot (`7450b56`) — do not backfill older dates

Parent live suite after deploying `7450b56` (grant n=20, venue n=5, accessibility n=4). Older QA logs with Nov 29/Dec 4 deadline pairing are **pre-`ecfa`** and are not evidence against this commit.

| Suite | Result | Notes |
| --- | --- | --- |
| Grant coverage | 16/20 pass, 3 empty summary, 1 refusal | No dumps reported. Model wording varies (full pass/flight/hotel sentences; one shorter “travel and lodging”). |
| Venue travel time | 4/5 pass, 1 refusal | Clash Dec4/Nov30 **not reproduced**. Passing text was LLM: additional travel time between properties (not a canned formatter). |
| Accessibility deadline | 4/4 | Nov. 13 and November 14th; no Dec 4; no Nov 29. |

**Not claimed:** production-valid under Nova variation. Re-run after any later commit.

## Regression map

| Concern | Tests / evals |
| --- | --- |
| Quote / punctuation / snap | `tests/unit/test_verify.py` |
| Nested repaired source | `tests/unit/test_source_recovery.py`, `test_repaired_nested_source_claims_are_verified` |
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

`docs/HLD.md` no longer describes extractive timeout fallback; that path was removed for LLM mode in `7450b56`. Live-confirmed snapshot in this journal remains `7450b56`. PR #1 quality-code `ad4808f` is not claimed live by the GitHub OIDC deploy work; see [GITHUB_AWS_DEPLOY.md](./GITHUB_AWS_DEPLOY.md).
