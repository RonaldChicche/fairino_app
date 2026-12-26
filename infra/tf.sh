#!/usr/bin/env bash
# Corre Terraform sobre un ambiente, con el estado en S3 (D59).
#   infra/tf.sh dev plan
#   infra/tf.sh dev apply
# La primera vez en una cuenta: infra/tf.sh dev create-state
set -euo pipefail
cd "$(dirname "$0")"
env="${1:?ambiente: dev o prod}"; action="${2:?acción de terraform}"; shift 2
[[ -f "$env.tfvars" ]] || { echo "No existe infra/$env.tfvars" >&2; exit 1; }
bucket="glambot-tfstate-$(aws sts get-caller-identity --query Account --output text)"

if [[ "$action" == create-state ]]; then
  aws s3api head-bucket --bucket "$bucket" 2>/dev/null || aws s3api create-bucket --bucket "$bucket" --region us-east-1 >/dev/null
  aws s3api put-public-access-block --bucket "$bucket" --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
  aws s3api put-bucket-versioning --bucket "$bucket" --versioning-configuration Status=Enabled
  aws s3api put-bucket-encryption --bucket "$bucket" --server-side-encryption-configuration '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'
  aws s3api put-bucket-tagging --bucket "$bucket" --tagging 'TagSet=[{Key=Project,Value=glambot}]'
  echo "Estado de Terraform en $bucket"
  exit
fi

terraform init -input=false -reconfigure -backend-config="bucket=$bucket" -backend-config="key=$env/terraform.tfstate" >/dev/null
case "$action" in
  plan | apply | destroy | refresh | import) exec terraform "$action" -var-file="$env.tfvars" "$@" ;;
  *) exec terraform "$action" "$@" ;;
esac
