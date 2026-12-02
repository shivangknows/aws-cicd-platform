#!/usr/bin/env bash
# One-time setup: creates the S3 bucket (versioned, encrypted) and DynamoDB
# table that Terraform uses for remote state + locking.
#
# Usage: ./bootstrap-backend.sh <region> <globally-unique-bucket-name>
# Example: ./bootstrap-backend.sh ap-south-1 tfstate-shivang-cicd-2026

set -euo pipefail

REGION="${1:?Usage: $0 <region> <bucket-name>}"
BUCKET="${2:?Usage: $0 <region> <bucket-name>}"
TABLE="terraform-locks"

echo "Creating S3 bucket: $BUCKET in $REGION ..."
if [ "$REGION" = "us-east-1" ]; then
  aws s3api create-bucket --bucket "$BUCKET" --region "$REGION"
else
  aws s3api create-bucket --bucket "$BUCKET" --region "$REGION" \
    --create-bucket-configuration LocationConstraint="$REGION"
fi

aws s3api put-bucket-versioning --bucket "$BUCKET" \
  --versioning-configuration Status=Enabled

aws s3api put-bucket-encryption --bucket "$BUCKET" \
  --server-side-encryption-configuration '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'

aws s3api put-public-access-block --bucket "$BUCKET" \
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

echo "Creating DynamoDB lock table: $TABLE ..."
aws dynamodb create-table \
  --table-name "$TABLE" \
  --attribute-definitions AttributeName=LockID,AttributeType=S \
  --key-schema AttributeName=LockID,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --region "$REGION"

cat <<EOF

Done. Now fill these into infra/environments/dev/backend.tf:

  bucket         = "$BUCKET"
  key            = "aws-cicd-platform/dev/terraform.tfstate"
  region         = "$REGION"
  dynamodb_table = "$TABLE"
  encrypt        = true

EOF
