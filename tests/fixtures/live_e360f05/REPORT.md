# Live `e360f05` — executor-reported (not locally inspected)

**Do not treat this file as an inspected raw dump.** Parent-box `/workspace` artifacts
from the live run were lost when the assistant environment was replaced during audit.
Numbers below were reported by the live executor / operator and copied here so the
evidence lives in Git.

- **Commit:** `e360f0595be8cb9cd036f4175e7b7150fdfe39df`
- **Packaging (reported):** exact-source Git blobs **169/169**; Lambda app **22/22**; frontend **22/22**
- **Lambda CodeSha256 (reported):** `5YmHwC1l67F2x2uWEqIchnjltTn9UMvR90cG6q875bY=`
- **Amplify:** job 11 succeeded; Basic Auth preserved
- **Cold n31 (reported):** grant **15/16**, venue **4/4**, accessibility **strict 4/4**, other **7/7**; no quotes over 600 characters; **not production-valid**
- **Cold grant_02 (reported):** omitted hotel; retry recovered
- **Semantic stress generic (reported):** **23/25**; all 3 `expenses`/`pay` paraphrases dropped hotel
- **Students (reported):** visible age 21 omitted despite underlying claims (scorer also flawed)
- **Eligibility (reported):** coarse “not affiliated with AWS” wording warrants review; do not invent a stricter categorical

Raw JSON traces for this run are **not** in this directory. Earlier inspected traces remain in
`tests/fixtures/live_9f554ba/` and `tests/fixtures/live_68dd830/`.
