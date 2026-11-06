# GitHub Actions → existing AWS (OIDC)

This branch adds **CI on pull requests** and a **manual, protected production deploy** for the services that already exist. It does not change application logic, DynamoDB, Bedrock KB ingest, CORS, Lambda environment variables, or Amplify basic auth.

**Do not treat this pull request as a production deploy.** Live IAM (OIDC provider + deploy role) is created only after an explicit later approval, by running the bootstrap script with `--apply --yes`. The default deploy workflow is a build-only dry-run.

## Observed commits (this work)

These are **observations**, not a live-tag baseline that the workflow enforces.

| SHA | What it is | Claim in this PR |
| --- | --- | --- |
| `31a2392` | `feat/github-aws-deploy` starting point (docs journal of RAG failures) | Branch base for this isolated work |
| `7450b56` | Last **live-confirmed** snapshot in `docs/BUILD-LOG.md` | Do not assume it is still live if a later parent deploy moved |
| `ad4808f` | PR #1 quality-code commit; parent was deploying it when this branch was written | **Not deployed by this PR. Do not claim it live here.** |
| `c4a7b2a` | PR #1 tip observed 2026-11-06 (`Pin BUILD-LOG to code commit ad4808f`) | Integrate later if that tip moves; this PR does not edit `cursor/abw-connect-mvp-50e0` |

There is **no true baseline enforcement yet**. `expected_source_commit` is optional on dry-run (a missing `aws-live/*` tag does not fail a first manual dry-run). On **apply**, `expected_source_commit` is required unless `first_bootstrap` is set. After a successful apply, Lambda is tagged `abw:source-commit` and git tag `aws-live/<sha>` is pushed.

Database / KB ingest stays a separate, future gated path. Out of scope here.

## What the workflows do

1. **Prepare / CI** (`.github/workflows/ci.yml`) — on every pull request: pytest, mock evals, frontend tests, bootstrap **dry-run**. Python **3.13** to match the live Lambda runtime. No AWS credentials.
2. **Protected production** (`.github/workflows/deploy-production.yml`) — `workflow_dispatch` only.
   - Default: build + zip only (dry-run). No OIDC, no AWS mutations, no production smoke.
   - `apply=true`: GitHub Environment `production` (required reviewers) → OIDC assume `AWS_DEPLOY_ROLE_ARN` → deploy the **exact verified SHA** artifact from the build job.
3. **OIDC role** — one-time CloudFormation (`infra/github-oidc-deploy-role.yaml`) via `scripts/bootstrap_github_deploy_role.py`. Not executed in this PR.
4. **Deploy snapshot** — Lambda `abw-connect-api` **code only** (env preserved) + Amplify app `d3ro9bqm96vlzx` branch `main` static zip (basic auth preserved) + smoke: backend `/api/health` **200**, frontend **401**.

Live Lambda runtime is **Python 3.13**. Packaging uses 3.13. The deploy role **cannot** call `lambda:UpdateFunctionConfiguration`, so this path cannot change runtime or env.

## Resources (not secrets)

| Resource | Value | This path may |
| --- | --- | --- |
| GitHub repo | `DotBion/abw-connect` | OIDC `sub` |
| GitHub Environment | `production` | OIDC `sub` + approval gate |
| IAM role name | `abw-connect-github-deploy` | created once by bootstrap, after approval |
| Secret | `AWS_DEPLOY_ROLE_ARN` | role ARN only; **no access keys** |
| Lambda | `abw-connect-api` | `UpdateFunctionCode` + observe/tag |
| Amplify | `d3ro9bqm96vlzx` / `main` | zip create/start deployment |
| Region | `us-east-1` (override with `AWS_REGION` var) | |

Frontend default smoke URL: `https://main.d3ro9bqm96vlzx.amplifyapp.com` (401 means basic auth is still on).

## One-time owner steps (after this PR is merged or while it is open)

Do these in order. **Stop after step 1 until you explicitly approve live IAM in a later turn.**

### 1. GitHub Environment `production` (no AWS yet)

In `DotBion/abw-connect` → Settings → Environments → **New environment** → `production`:

1. Enable **required reviewers** (protected production).
2. Optionally limit which branches can deploy.
3. **Do not** add `AWS_ACCESS_KEY_ID` or `AWS_SECRET_ACCESS_KEY`.
4. Add a **repository** variable (used at zip-build time, before environment approval):
   - `ABW_API_BASE_URL` — API Gateway origin, no trailing slash (baked into the static frontend as `NEXT_PUBLIC_API_URL` and used for backend smoke).
5. Optional repository/environment variables:
   - `AWS_REGION` (default `us-east-1`)
   - `ABW_FRONTEND_URL` (default `https://main.d3ro9bqm96vlzx.amplifyapp.com`)
6. Leave secret `AWS_DEPLOY_ROLE_ARN` empty until step 2 succeeds.

You can already run **Actions → Deploy production** with `apply` **unchecked**. That is a dry-run: tests + zips only. A missing live git tag must not fail that run.

### 2. AWS bootstrap (live IAM) — only after explicit approval

Uses the **default AWS credential chain** on the machine that runs it (admin/SSO/profile). The script refuses access keys on argv.

Preview (safe, default):

```bash
python scripts/bootstrap_github_deploy_role.py
```

Create the stack **only when approved**:

```bash
python scripts/bootstrap_github_deploy_role.py --apply --yes
```

- Stack / role name: `abw-connect-github-deploy`
- Trust: `repo:DotBion/abw-connect:environment:production` (`StringEquals`, no `repo:…:*`)
- If the account already has `token.actions.githubusercontent.com`, the script reuses it and does not create a second provider
- If the stack already exists, the script prints outputs and does not update
- Copy output `DeployRoleArn` into GitHub Environment secret **`AWS_DEPLOY_ROLE_ARN`**
- Least privilege: Lambda code + Amplify zip on the named app/function only; explicit deny of Lambda config, Amplify app/branch updates, DynamoDB, Bedrock, S3, API Gateway, IAM, Secrets Manager

If a parent change already created role `abw-connect-github-deploy`, do **not** create a second role. Put that existing ARN in `AWS_DEPLOY_ROLE_ARN` and skip `--apply`.

### 3. First real deploy (still gated)

1. Actions → **Deploy production** → Run workflow.
2. Check **apply**.
3. Set `expected_source_commit` to the full SHA you intend to ship (the workflow checkout must match).
4. First time there is no prior SHA to name: check **first_bootstrap** instead.
5. Approve the `production` environment request.
6. Confirm smoke: backend **200**, frontend **401**.
7. Confirm git tag `aws-live/<sha>` and Lambda tag `abw:source-commit`.

The workflow never prints Lambda env values, Amplify basic-auth settings, or presigned upload URLs.

## Docs vs live product

- Live Lambda runtime is **Python 3.13**. `docs/AWS_DEPLOY.md` and CI match that. This path does not change the runtime.
- Extractive timeout fallback for **LLM mode** was removed in `7450b56` (see `docs/BUILD-LOG.md` F4). HLD / AWS deploy / local setup docs on this branch no longer say timeouts fall back to extractive. Empty/timeout LLM answers refuse or leave the summary empty; they do not dump retrieved Terms text.
- `docs/BUILD-LOG.md` on PR #1 still notes the old HLD line until that branch picks up this HLD fix.

## Out of scope

- Production deploy from this PR
- Creating IAM before you approve `--apply --yes`
- Long-lived AWS keys in GitHub
- DynamoDB tables, Bedrock KB ingest, CORS, Lambda env, Amplify basic auth
- Claiming `ad4808f` is live because of this work
