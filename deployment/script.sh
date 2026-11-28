#!/bin/bash
# Deploy the demo apps WITHOUT New Relic.
# Usage: ./script.sh [apply|delete]
#
# Optional env:
#   DOCKER_USER          image prefix used when building images (default: sd4797)
#   DOCKERHUB_USERNAME / DOCKERHUB_TOKEN [/ DOCKERHUB_EMAIL]
#                        only needed if images are in a PRIVATE Docker Hub repo.
#                        Never hard-code credentials in this file.
set -uo pipefail
cd "$(dirname "$0")"

ACTION=${1:-apply}
NAMESPACE="default"
DOCKER_USER="${DOCKER_USER:-sd4797}"
APP_DIR="app"

render() {
    # Render manifests with the chosen image prefix into a temp dir
    OUT=$(mktemp -d)
    for f in "$APP_DIR"/*.yaml; do
        sed "s#image: sd4797/#image: ${DOCKER_USER}/#" "$f" > "$OUT/$(basename "$f")"
    done
    echo "$OUT"
}

if [[ "$ACTION" == "apply" ]]; then
    # appsettings.json for the .NET API -> Kubernetes secret
    RENDERED=$(render)
    jq '.' appsettings.test.json > appsettings.json
    export appSettingsBase64=$(base64 -w 0 < appsettings.json)
    envsubst < secret.yaml > "$RENDERED/secret-backend.yaml"

    if [[ -n "${DOCKERHUB_USERNAME:-}" && -n "${DOCKERHUB_TOKEN:-}" ]]; then
        kubectl create secret docker-registry dockerhub-secret \
            --docker-server=https://index.docker.io/v1/ \
            --docker-username="$DOCKERHUB_USERNAME" \
            --docker-password="$DOCKERHUB_TOKEN" \
            --docker-email="${DOCKERHUB_EMAIL:-none@example.com}" \
            --namespace=$NAMESPACE \
            --dry-run=client -o yaml | kubectl apply -f -
    fi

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
else
    echo "Usage: $0 [apply|delete]"
    exit 1
fi
