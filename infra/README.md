# ABW Connect infrastructure (Terraform)

Infrastructure as code for the ABW Connect stack: the Lambda API, the HTTP API in front of it,
the DynamoDB tables, the Bedrock knowledge base with its S3 source bucket and S3 Vectors store,
the IAM roles and the Amplify frontend app. It mirrors the stack that is live today (the F19
deploy, commit `8e88e93`) so a new environment can be created from code.

**Status.** Applied and checked in a separate **staging** environment only (`abw-connect-staging`).
The live stack is **not imported** and Terraform has never touched it. Do not apply `envs/prod.tfvars`
until the import steps below are done.

## What it creates

| File | Resources |
| --- | --- |
| `main.tf` | AWS provider, default tags, shared locals |
| `lambda.tf` | `<prefix>-api` function (python3.13, x86_64, 1024 MB, 60 s, handler `app.lambda_handler.handler`), its log group |
| `api_gateway.tf` | HTTP API with a single `$default` route, AWS_PROXY integration (payload 2.0, 30 s), `$default` auto-deploy stage, CORS, invoke permission |
| `dynamodb.tf` | `<prefix>-conversations`, `-turns`, `-feedback`, `-unanswered` (on demand, with the `status-created_at-index` index) |
| `iam.tf` | Lambda execution role and policy, Bedrock knowledge-base role and policy |
| `s3_kb.tf` | KB source bucket (private, AES256), the `kb/` documents and their `*.metadata.json` sidecars |
| `bedrock_kb.tf` | S3 Vectors bucket and index, knowledge base, S3 data source, ingestion trigger |
| `amplify.tf` | Repository-less Amplify app and `main` branch (optional, `create_amplify`) |
| `outputs.tf` | API endpoint, ids, table names, frontend URL |

Knowledge-base settings (same as live): Titan Text Embeddings v2, 1024 dimensions, float32, vector store
**Amazon S3 Vectors** (cosine), fixed-size chunking 512 tokens with 20% overlap, data source prefix `kb/`.
There is no OpenSearch Serverless collection, so nothing here bills by the hour.

## Variables

Everything environment-specific is a variable. See `variables.tf`; the ones you will change:

| Variable | Meaning |
| --- | --- |
| `name_prefix` | Prefix for every name and for `DDB_TABLE_PREFIX`. `abw-connect-staging` for staging, `abw-connect` for live. |
| `lambda_zip_path` | Zip built by `scripts/package_lambda.sh` |
| `kb_source_dir` | Folder with the KB documents (the repo `kb/`) |
| `upload_kb`, `start_ingestion` | Let Terraform upload the documents and start the ingestion job |
| `create_amplify` | Create the Amplify app and branch |
| `kb_force_destroy` | Let `terraform destroy` empty and delete the buckets (staging only) |

No secrets are stored in the code or in the state. Account id, region, knowledge-base id and the API URL
come from the provider, data sources and resource attributes at plan time.

## Create a staging environment

You need Terraform 1.9 or newer, the AWS CLI, and AWS credentials with rights to create these resources.
Bedrock model access for `amazon.nova-lite-v1:0` and `amazon.titan-embed-text-v2:0` must already be enabled.

```bash
# 1. Build the Lambda zip from the committed backend/app tree.
#    PIP_CONSTRAINT pins the dependencies to the versions inside the live zip.
PIP_CONSTRAINT=infra/lambda-constraints.txt bash scripts/package_lambda.sh      # writes lambda-dist/abw-connect-backend.zip

# 2. Plan and apply (local state; see backend.tf for remote state).
cd infra
terraform init
terraform fmt -check -recursive && terraform validate
terraform plan  -var-file=envs/staging.tfvars -out=staging.tfplan
terraform apply staging.tfplan
```

Apply uploads `kb/`, creates the knowledge base and runs the ingestion job (the AWS CLI must be on the PATH).
A second `terraform plan` should report no changes.

### Deploy the frontend (outside Terraform)

Live uses a repository-less Amplify app with zip deployments. Terraform cannot upload a zip, so after apply:

```bash
API=$(terraform output -raw api_endpoint); APP=$(terraform output -raw amplify_app_id)
( cd ../frontend && npm ci && NEXT_PUBLIC_API_URL="$API" npm run build )       # static export in frontend/out
( cd ../frontend/out && zip -qr ../../frontend.zip . )
aws amplify create-deployment --app-id "$APP" --branch-name main                # returns jobId and zipUploadUrl
curl -X PUT -H 'Content-Type: application/zip' --data-binary @../frontend.zip "<zipUploadUrl>"
aws amplify start-deployment --app-id "$APP" --branch-name main --job-id <jobId>
```

Basic Auth is not managed by Terraform on purpose: `aws_amplify_branch` would store the credentials in
the Terraform state. Enable it outside Terraform if the environment needs it.

## State backend

`backend.tf` holds a commented S3 backend. For shared environments create a versioned, encrypted state bucket
outside this stack, copy `envs/example.backend.hcl` to `envs/<env>.backend.hcl`, fill it in and run
`terraform init -backend-config=envs/<env>.backend.hcl`. Backend config files are git-ignored.

## Known differences from live

The staging parity check found these. Everything else (runtime, handler, memory, timeout, environment variable
names and values, API routes, integration, stage, CORS allow-lists, DynamoDB keys and indexes, KB embedding and
chunking settings, vector index settings, S3 encryption and public-access block, Amplify rules) matched.

| Item | Live | Terraform | Why |
| --- | --- | --- | --- |
| Lambda log permissions | `logs:*` actions on all log groups in the account | `CreateLogStream` and `PutLogEvents` on the function's own log group | Least privilege; Terraform creates the log group |
| KB role, vector index resource | `index/*` | the one index | Least privilege |
| Tags | `ManagedBy=abw-deploy` | `ManagedBy=terraform`, plus `Environment` | Provenance |
| API CORS `AllowCredentials` | not set | `false` | Provider default |
| Amplify Basic Auth | on | off | Not managed in Terraform (see above) |
| Lambda `CodeSha256` | hash of the live zip | hash of a rebuilt zip | Rebuilt zip has the same Python files; only console-script shebangs and `RECORD` files differ |
| KB sidecars | The live bucket's `*.metadata.json` files have no `retrieval_date` | The repo's sidecars include it | The repo and the live bucket have diverged; it has `includeForEmbedding: false` |

## Importing the live stack (not done)

1. `terraform init`, then `terraform import` each resource of `envs/prod.tfvars`
   (functions, roles, tables, API, KB, data source, buckets, Amplify app and branch).
2. Run `terraform plan -var-file=envs/prod.tfvars`. Expect only the intentional differences above
   (tags, narrower IAM). Fix the code, not the live resource, for anything else.
3. Keep `upload_kb=false` and `start_ingestion=false` for prod until the KB bucket content is reconciled.
4. Only then apply, with review.

## Cost and teardown

Nothing in this stack is provisioned by the hour. Idle cost is small: on-demand DynamoDB, a small S3 Vectors
index, a few S3 objects, Lambda, HTTP API and Amplify hosting are all pay-per-use. Estimates are not verified
against the AWS Price List. Bedrock calls (Nova Lite, Titan embeddings) are billed per token.

```bash
cd infra
terraform destroy -var-file=envs/staging.tfvars
```

`kb_force_destroy = true` (set in `envs/staging.tfvars`) lets destroy remove the non-empty buckets.
