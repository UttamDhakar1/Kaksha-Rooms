#!/usr/bin/env bash
# Build the frontend against the deployed API and publish it to S3 + CloudFront.
# Usage (Git Bash, from repo root): bash scripts/deploy_frontend.sh
set -euo pipefail
STACK_NAME="${STACK_NAME:-kaksha-rooms}"
REGION="${AWS_REGION:-us-east-1}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

out() {
  aws cloudformation describe-stacks --stack-name "$STACK_NAME" --region "$REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text | tr -d '\r'
}
API_URL=$(out ApiUrl); BUCKET=$(out SiteBucketName); DIST=$(out DistributionId); SITE=$(out SiteUrl)
echo "API=$API_URL  bucket=$BUCKET  distribution=$DIST"

cd "$ROOT/frontend"
[[ -d node_modules ]] || npm ci
VITE_API_URL="$API_URL" npm run build

# Hashed assets: cache for a year. index.html: always revalidate.
aws s3 sync dist "s3://$BUCKET" --delete --exclude index.html \
  --cache-control "public,max-age=31536000,immutable" --region "$REGION"
aws s3 cp dist/index.html "s3://$BUCKET/index.html" \
  --cache-control "no-cache" --content-type "text/html" --region "$REGION"
aws cloudfront create-invalidation --distribution-id "$DIST" --paths "/index.html" "/" >/dev/null

echo "Live: $SITE"
