# Copy to envs/<env>.backend.hcl, fill in, and run:
#   terraform init -backend-config=envs/<env>.backend.hcl
bucket       = "REPLACE_WITH_STATE_BUCKET"
key          = "abw-connect/REPLACE_ENV/terraform.tfstate"
region       = "us-east-1"
encrypt      = true
use_lockfile = true
