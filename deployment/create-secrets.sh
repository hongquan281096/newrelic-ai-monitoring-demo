#!/bin/bash
# Generate the two git-ignored files that hold secrets:
#   deployment/secrets/secrets.yaml   (ai-secrets + newrelic-license-key Kubernetes secrets)
#   deployment/newrelic/values.yaml   (nri-bundle Helm values with the license key)
#
# Usage: ./create-secrets.sh
#   NR_LICENSE_KEY  New Relic "INGEST - LICENSE" key (prompted, hidden, if not set)
#   OPENAI_API_KEY  OpenAI key; leave empty to use the free in-cluster Ollama ("ollama")
#   CLUSTER_NAME    cluster name shown in New Relic (default: sd4797-k3s-cluster)
set -euo pipefail
cd "$(dirname "$0")"

if [[ -z "${NR_LICENSE_KEY:-}" ]]; then
    read -rsp "New Relic INGEST - LICENSE key: " NR_LICENSE_KEY; echo
fi
[[ -n "$NR_LICENSE_KEY" ]] || { echo "License key is required"; exit 1; }
OPENAI_API_KEY="${OPENAI_API_KEY:-ollama}"
CLUSTER_NAME="${CLUSTER_NAME:-sd4797-k3s-cluster}"

b64() { printf '%s' "$1" | base64 -w 0; }

umask 077
cat > secrets/secrets.yaml <<EOF
---
apiVersion: v1
kind: Secret
metadata:
  name: ai-secrets
  namespace: default
type: Opaque
data:
  openai-api-key: "$(b64 "$OPENAI_API_KEY")"
---
apiVersion: v1
kind: Secret
metadata:
  name: newrelic-license-key
  namespace: default
type: Opaque
data:
  NEW_RELIC_LICENSE_KEY: "$(b64 "$NR_LICENSE_KEY")"
EOF

sed -e "s#__NR_LICENSE_KEY__#${NR_LICENSE_KEY}#" \
    -e "s#__CLUSTER_NAME__#${CLUSTER_NAME}#" \
    newrelic/values.yaml.sample > newrelic/values.yaml

echo "Created secrets/secrets.yaml and newrelic/values.yaml (both git-ignored)."
echo "Cluster name: $CLUSTER_NAME | LLM key: $([[ "$OPENAI_API_KEY" == ollama ]] && echo 'ollama (local)' || echo 'OpenAI')"
