#!/bin/bash
# Deploy New Relic (nri-bundle) + the demo apps WITH New Relic agents.
# Usage: ./script-with-newrelic.sh [apply|delete] [force]
#
# Prerequisites (see docs/SD4797-setup-notes.md):
#   newrelic/values.yaml      created by ./create-secrets.sh (contains the license key, git-ignored)
#   secrets/secrets.yaml      created by ./create-secrets.sh (git-ignored)
# Optional env: DOCKER_USER (image prefix, default sd4797)
set -uo pipefail
cd "$(dirname "$0")"

ACTION=${1:-apply}
FORCE=${2:-}
NAMESPACE="default"
DOCKER_USER="${DOCKER_USER:-sd4797}"
APP_DIR="app-with-newrelic"
VALUES_FILE="newrelic/values.yaml"
CHECKSUM_FILE=".values_checksum"

render() {
    OUT=$(mktemp -d)
    for f in "$APP_DIR"/*.yaml; do
        sed "s#image: sd4797/#image: ${DOCKER_USER}/#" "$f" > "$OUT/$(basename "$f")"
    done
    echo "$OUT"
}

deploy_bundle() {
    helm repo add newrelic https://helm-charts.newrelic.com 2>/dev/null || true
    helm repo update newrelic
    helm upgrade --install newrelic-bundle newrelic/nri-bundle \
        -n newrelic --values "$VALUES_FILE" --create-namespace
    echo "$NEW_CHECKSUM" > "$CHECKSUM_FILE"
    echo "Waiting for New Relic pods to become ready..."
    kubectl -n newrelic rollout status deploy -l app.kubernetes.io/instance=newrelic-bundle --timeout=300s || true
    kubectl -n newrelic wait --for=condition=Available deploy --all --timeout=300s || true
}

if [[ "$ACTION" == "apply" ]]; then
    [[ -f "$VALUES_FILE" ]] || { echo "Missing $VALUES_FILE - run ./create-secrets.sh first"; exit 1; }

    echo "Setting up New Relic..."
    NEW_CHECKSUM=$(sha256sum "$VALUES_FILE" | awk '{print $1}')
    OLD_CHECKSUM=$(cat "$CHECKSUM_FILE" 2>/dev/null || true)
    echo "NEW_CHECKSUM: $NEW_CHECKSUM and OLD_CHECKSUM: $OLD_CHECKSUM"

    if [[ "$FORCE" == "force" ]]; then
        echo "Force flag detected - deploying newrelic-bundle regardless of checksum."
        deploy_bundle
    elif [[ "$NEW_CHECKSUM" != "$OLD_CHECKSUM" ]]; then
        echo "values.yaml changed or first-time setup - deploying newrelic-bundle..."
        deploy_bundle
    else
        echo "values.yaml unchanged - skipping newrelic-bundle deployment."
    fi

    # New Relic config + auto-instrumentation (CRDs come from k8s-agents-operator)
    kubectl wait --for=condition=Established crd/instrumentations.newrelic.com --timeout=120s || true
    kubectl apply -f newrelic/instrumentation.yaml
    kubectl apply -f newrelic/newrelic-config.yaml

    # Secrets (OpenAI/Ollama key + New Relic license key) and appsettings for .NET
    RENDERED=$(render)
    jq '.' appsettings.test.json > appsettings.json
    export appSettingsBase64=$(base64 -w 0 < appsettings.json)
    envsubst < secret.yaml > "$RENDERED/secret-backend.yaml"

    kubectl apply -f secrets/ -n $NAMESPACE
    kubectl apply -f "$RENDERED/" -n $NAMESPACE

    rm -f appsettings.json
    rm -rf "$RENDERED"

    if kubectl get secret appsettings-backend -n $NAMESPACE &> /dev/null; then
        echo "Secret created successfully."
    else
        echo "Failed to create secret."
        exit 1
    fi

    for app in backend-api frontend ai-chatbot; do
        echo "Waiting for $app pod to be ready..."
        if kubectl wait --for=condition=Ready pod -l app=$app -n $NAMESPACE --timeout=300s; then
            echo "$app pod is running."
        else
            echo "$app pod failed to reach running state."
            kubectl get pods -n $NAMESPACE
            exit 1
        fi
    done
elif [[ "$ACTION" == "delete" ]]; then
    echo "Deleting resources..."
    kubectl delete -f "$APP_DIR/" -n $NAMESPACE --ignore-not-found
    kubectl delete secret appsettings-backend -n $NAMESPACE --ignore-not-found
    kubectl delete -f newrelic/instrumentation.yaml --ignore-not-found
    kubectl delete -f newrelic/newrelic-config.yaml --ignore-not-found
else
    echo "Usage: $0 [apply|delete] [force]"
    exit 1
fi
