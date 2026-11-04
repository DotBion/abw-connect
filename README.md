# ABW Connect

Source-backed AI assistant for **AWS All Builders Welcome (ABW)** grant recipients and alumni advisors.

ABW Connect answers questions from official re:Invent and ABW pages, plus labeled alumni experience. It retrieves passages, checks that they actually support an answer, resolves conflicts between sources, generates claims, and **drops any claim whose quote is not verbatim in the stored source** or whose numbers and dates do not match that quote. Alumni experience is labeled as personal experience and never overrides official guidance.

> **Where is the code?** Until it is merged, the full MVP lives on branch [`cursor/abw-connect-mvp-50e0`](https://github.com/DotBion/abw-connect/tree/cursor/abw-connect-mvp-50e0) / [pull request #1](https://github.com/DotBion/abw-connect/pull/1). Check out that branch to run the app. After merge, the layout and commands below apply on `main`.

## Features

- Chat UI with citation chips (source title, section, link)
- Alumni-experience badge on personal write-ups
- Conflict callout when official sources disagree (for example the Nov. 13 vs November 14th accessibility-request deadlines)
- Thumbs up/down feedback and “flag as unanswered”
- Advisor view of unanswered questions and feedback
- Multi-turn chat: follow-ups rewritten into a standalone question; history is never used as evidence
- Task-request detection (“write an email for me”) → polite decline plus relevant information
- Extractive and LLM generators, with timeout fallback to extractive
- Mock/offline mode so the app and tests run with **no AWS credentials**

## Architecture

```text
  Browser (Next.js :3000)
            |
            |  POST /api/chat
            v
  FastAPI (local :8000  or  Lambda + API Gateway)
            |
            +-- classify (greeting / task / in-domain)
            +-- rewrite follow-up  (history is context only)
            +-- Retrieve  (Bedrock KB  or  local lexical index over kb/)
            +-- support check  →  refuse + log unanswered if nothing supports
            +-- conflict resolver  (compatible / exception / superseded / unresolved)
            +-- generate claims  (Bedrock Converse  or  extractive quotes)
            +-- verify  (quote in source; numbers/dates match)  →  drop failures
            |
            +-- DynamoDB (or in-memory mock): chat, feedback, unanswered
            v
  Cited answer, conflict notes, suggestions
```

| Layer | Local (mock) | AWS (opt-in) |
| --- | --- | --- |
| Frontend | Next.js + Tailwind at http://localhost:3000 | Amplify Hosting |
| API | FastAPI at http://localhost:8000 | API Gateway → Lambda (Mangum) |
| Retrieval | Lexical index over `kb/` | Bedrock Knowledge Bases **Retrieve** |
| Generation | Extractive quotes | Bedrock Converse (`BEDROCK_MODEL_ID`) |
| Persistence | In-memory store | DynamoDB |
| Auth | None in the MVP | Cognito later |

Runtime retrieval is **Retrieve only**. Generation, support checking, conflict resolution, and verification stay in the application.

## Repository layout

```text
frontend/     Next.js chat UI + advisor view
backend/      FastAPI app (routes, RAG pipeline, AWS adapters + mocks)
kb/           Markdown sources + Bedrock `.metadata.json` sidecars
tests/        API, unit, and integration tests
evals/        Per-item and multi-turn eval cases
docs/         HLD, API, local setup, AWS deploy, KB source log
scripts/      Upload kb/ to S3 and start a Knowledge Base ingestion job
```

These paths exist on the MVP branch (and on `main` after PR #1 merges).

## Quick start (mock mode)

No AWS account or credentials required.

```bash
git checkout cursor/abw-connect-mvp-50e0   # until PR #1 is merged

# backend
cd backend
python3 -m venv .venv
source .venv/bin/activate                  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# frontend (another terminal)
cd frontend
npm install
cp .env.example .env.local                 # NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev
```

Open http://localhost:3000. Try *When is the deadline to request accessibility accommodations?* to see the official Nov. 13 vs November 14th conflict. Advisor view: http://localhost:3000/advisor.

Health check: `curl -s http://localhost:8000/api/health`

Step-by-step: [docs/LOCAL_SETUP.md](docs/LOCAL_SETUP.md) (on the MVP branch until merge).

## Enabling AWS mode

Real Bedrock and DynamoDB are **opt-in**. Never commit credentials; ship `.env.example` only.

1. Copy `backend/.env.example` to `backend/.env`.
2. Set `ABW_USE_AWS=true`, `AWS_REGION`, and a named `AWS_PROFILE` (or the usual AWS env vars).
3. Set `BEDROCK_KB_ID`, `BEDROCK_MODEL_ID`, `DDB_TABLE_PREFIX`, and `S3_KB_BUCKET`.
4. Upload and ingest the knowledge base: `python scripts/upload_kb.py`
5. Create DynamoDB tables as described in [docs/AWS_DEPLOY.md](docs/AWS_DEPLOY.md).

`GENERATOR_MODE=llm` (or `auto` with AWS enabled) uses Bedrock Converse. Timeouts fall back to extractive.

## Docs

- [High-level design](docs/HLD.md)
- [API](docs/API.md)
- [Local setup](docs/LOCAL_SETUP.md)
- [AWS deployment](docs/AWS_DEPLOY.md)
- [Knowledge base sources](docs/KB_SOURCES.md)

On `main` before merge, open those files on [`cursor/abw-connect-mvp-50e0`](https://github.com/DotBion/abw-connect/tree/cursor/abw-connect-mvp-50e0/docs) or in [PR #1](https://github.com/DotBion/abw-connect/pull/1).

## Tests

From the repo root on the MVP branch, with the backend virtualenv active (or `PYTHONPATH=backend`):

```bash
pip install -r backend/requirements.txt
pytest -q
PYTHONPATH=backend python -m evals.run_evals
```

Both pass with no AWS credentials.
