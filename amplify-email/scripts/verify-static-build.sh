#!/bin/sh
# Test static export without production AWS configuration.
set -eu
cd "$(dirname "$0")/.."
fixture=../src/aws-exports.js
if [ -e "$fixture" ] || [ -L "$fixture" ]; then
  printf '%s\n' 'Refusing to overwrite existing AWS configuration.' >&2
  exit 1
fi
(umask 077; set -C; cat > "$fixture" <<'CONFIG'
export default {
  aws_project_region: "us-east-1",
  aws_appsync_graphqlEndpoint: "https://example.invalid/graphql",
  aws_appsync_region: "us-east-1",
  aws_appsync_authenticationType: "API_KEY",
  aws_appsync_apiKey: "synthetic-test-only",
}
CONFIG
)
trap 'unlink "$fixture"' EXIT
NEXT_TELEMETRY_DISABLED=1 npm run build
test -s out/index.html
