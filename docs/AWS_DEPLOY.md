# AWS deployment notes

Local mock mode is the default. This document is the path to Amplify + Lambda + API Gateway + DynamoDB + Bedrock once the MVP is stable.

## Frontend — Amplify Hosting

- App root: `frontend/`
- Build: `npm ci && npm run build`
- Output: Next.js (Amplify Hosting supports the Next.js SSR/static build)
- Environment: `NEXT_PUBLIC_API_URL=https://<api-gateway-custom-domain>`
- Connect the GitHub repo; branch deploys and HTTPS are managed by Amplify.
- Optional: Route 53 custom domain (for example `abwconnect.com`).

## Backend — Lambda + API Gateway

The FastAPI app is Lambda-ready via Mangum:

- Handler: `app.lambda_handler.handler` (or `app.main.handler`)
- Runtime: Python 3.12
- Package `backend/` (install `requirements.txt` into the bundle or a Lambda layer)
- API Gateway HTTP API (recommended) with a catch-all `$default` or `/api/{proxy+}` route, payload format 2.0
- Memory 1024 MB, timeout ≥ 29 s (Bedrock Retrieve + Converse must fit in one request)
- Environment:

  | Name | Example |
  | --- | --- |
  | `ABW_USE_AWS` | `true` |
  | `AWS_REGION` | `us-east-1` |
  | `BEDROCK_KB_ID` | `XXXXXXXXXX` |
  | `BEDROCK_MODEL_ID` | `amazon.nova-lite-v1:0` |
  | `DDB_TABLE_PREFIX` | `abw-connect` |
  | `CORS_ORIGINS` | `https://<amplify-domain>` |
  | `GENERATOR_MODE` | `auto` |
  | `LLM_TIMEOUT_S` | `15` |

Do not put access keys in Lambda env vars; use the function execution role.

## DynamoDB tables

Prefix defaults to `abw-connect`. On-demand billing is enough for the MVP.

| Table | Keys | Purpose |
| --- | --- | --- |
| `abw-connect-conversations` | PK `id` (S) | Conversation metadata (`profile_key`, timestamps) |
| `abw-connect-turns` | PK `conversation_id` (S), SK `turn_no` (N) | Turns (`answer_json`, `cited`, `kind`) |
| `abw-connect-feedback` | PK `id` (S) | Thumbs and comments |
| `abw-connect-unanswered` | PK `id` (S) | System refusals and user flags for advisors |

Optional GSI on `abw-connect-unanswered`: `status` + `created_at` for the advisor view.

## S3 + Bedrock Knowledge Base

1. Bucket for `kb/` objects (block public access).
2. Bedrock Knowledge Base with an S3 data source on `s3://$S3_KB_BUCKET/$S3_KB_PREFIX`.
3. Metadata filters: sidecar files `*.md.metadata.json` with `event_year` (NUMBER) and `source_type` (STRING).
4. Ingest: `python scripts/upload_kb.py` (uploads then `StartIngestionJob`).
5. Runtime uses **Retrieve**, not RetrieveAndGenerate. Application code still runs support check, resolver, generation, and verification.

## IAM (Lambda execution role)

Minimum actions (tighten resources to the specific KB, bucket, tables, and model):

- `bedrock:Retrieve` on the knowledge base
- `bedrock:InvokeModel` / `bedrock:Converse` on `BEDROCK_MODEL_ID`
- `s3:GetObject` on the KB bucket (only if the app reads objects directly; Retrieve usually does not need this)
- `dynamodb:GetItem`, `PutItem`, `UpdateItem`, `Query`, `Scan` on the four tables
- `logs:CreateLogGroup`, `logs:CreateLogStream`, `logs:PutLogEvents`

Bedrock KB itself needs a separate service role for S3 read + embedding model invoke (created in the Bedrock console).

## Cognito (later)

Not wired in the MVP. When added: Amplify Auth, API Gateway JWT authorizer, and a `sub` on conversation `profile_key`. Until then, conversations are scoped to `role:event_year:include_alumni`.

## Checklist

- [ ] Amplify app pointed at `frontend/`
- [ ] Lambda + HTTP API deployed; CORS matches the Amplify origin
- [ ] Four DynamoDB tables created
- [ ] S3 bucket + Bedrock KB ingested from `kb/`
- [ ] Lambda role can Retrieve, Converse, and read/write DynamoDB
- [ ] `ABW_USE_AWS=true` only on the deployed function, never in git
- [ ] Smoke `/api/health`, then the Nov 13 vs 14 accessibility question
