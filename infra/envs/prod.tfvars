# PRODUCTION values (placeholders, NOT applied).
#
# The live stack was created by hand and is NOT imported into Terraform state yet.
# Running `terraform apply` with this file in a fresh state would try to create a
# second copy and fail on name clashes (or, worse, collide). Import the live
# resources first and check that `terraform plan` shows no changes (see README.md).
name_prefix = "abw-connect"
environment = "prod"

lambda_zip_path = "../lambda-dist/abw-connect-backend.zip"
kb_source_dir   = "../kb"

# Live KB documents are managed by scripts/upload_kb.py today; keep Terraform away
# from them until the import is done.
upload_kb       = false
start_ingestion = false

kb_force_destroy = false
