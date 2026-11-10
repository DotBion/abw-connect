# Staging: every name starts with abw-connect-staging so nothing collides with live.
name_prefix = "abw-connect-staging"
environment = "staging"

# Built by scripts/package_lambda.sh (run it from the repo root first).
lambda_zip_path = "../lambda-dist/abw-connect-backend.zip"
kb_source_dir   = "../kb"

# Staging only: let terraform destroy remove the buckets with their contents.
kb_force_destroy = true
