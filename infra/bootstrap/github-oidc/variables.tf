variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "github_repo" {
  description = "GitHub repository allowed to assume the roles, as owner/name."
  type        = string
  default     = "DotBion/abw-connect"
}

variable "state_bucket_name" {
  description = "Terraform state bucket created by bootstrap/state (its `bucket` output)."
  type        = string
}

variable "create_oidc_provider" {
  description = "Create the GitHub OIDC identity provider. Leave false when the account already has token.actions.githubusercontent.com (it does: the live-app deploy stack created it). The provider is then only read, never changed."
  type        = bool
  default     = false
}

variable "staging_prefix" {
  type    = string
  default = "abw-connect-staging"
}

variable "prod_prefix" {
  description = "Name prefix of the NEW production copy. Never the live app's plain `abw-connect`."
  type        = string
  default     = "abw-connect-prod"
}

# ---- Live-app protection. Required on purpose (no defaults): the person applying this
# ---- directory must name the live resources so they get an explicit Deny.
variable "protected_api_ids" {
  description = "HTTP API ids of the hand-built live app. The deploy roles get an explicit Deny on them."
  type        = list(string)

  validation {
    condition     = length(var.protected_api_ids) > 0
    error_message = "List the live API id(s). The pipeline roles are denied on them."
  }
}

variable "protected_amplify_app_ids" {
  description = "Amplify app ids of the hand-built live app. Explicit Deny for the deploy roles."
  type        = list(string)

  validation {
    condition     = length(var.protected_amplify_app_ids) > 0
    error_message = "List the live Amplify app id(s). The pipeline roles are denied on them."
  }
}

variable "protected_kb_ids" {
  description = "Bedrock knowledge base ids of the hand-built live app. Explicit Deny for the deploy roles."
  type        = list(string)

  validation {
    condition     = length(var.protected_kb_ids) > 0
    error_message = "List the live knowledge base id(s). The pipeline roles are denied on them."
  }
}

variable "embedding_model_id" {
  type    = string
  default = "amazon.titan-embed-text-v2:0"
}

variable "bedrock_model_id" {
  type    = string
  default = "amazon.nova-lite-v1:0"
}
