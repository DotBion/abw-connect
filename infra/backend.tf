# Remote state (S3) for shared environments.
#
# The staging test run used LOCAL state (this block stays commented out) so no extra
# bucket is needed. For a shared environment, create a dedicated, versioned and
# encrypted state bucket OUTSIDE this stack, then uncomment and fill in
# `envs/<env>.backend.hcl` (see README.md). Never put credentials in this file.
#
# terraform {
#   backend "s3" {
#     # bucket       = "<your-state-bucket>"          # from envs/<env>.backend.hcl
#     # key          = "abw-connect/<env>/terraform.tfstate"
#     # region       = "us-east-1"
#     # encrypt      = true
#     # use_lockfile = true                            # S3-native locking (Terraform >= 1.10)
#   }
# }
