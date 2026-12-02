# Fill this in after running scripts/bootstrap-backend.sh.
# This file intentionally has placeholder values — Terraform refuses to
# init with a backend block present until you set real ones, which is a
# good guardrail against silently falling back to local state.

terraform {
  backend "s3" {
    bucket         = "tfstate-shivang-cicd-2026"
    key            = "aws-cicd-platform/dev/terraform.tfstate"
    region         = "ap-southeast-2"
    dynamodb_table = "terraform-locks"
    encrypt        = true
  }
}
