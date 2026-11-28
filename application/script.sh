#!/bin/bash
# Build Docker images for the 3 services, then either push them to Docker Hub
# or import them directly into the local K3s containerd (no registry needed).
#
# Usage: ./script.sh [with-newrelic|without-newrelic] [push|import]
#   DOCKER_USER  image prefix / Docker Hub username   (default: sd4797)
#   2nd arg      push   -> docker push (run `docker login` first)
#                import -> docker save | k3s ctr images import   (default)

set -euo pipefail
cd "$(dirname "$0")"

DOCKER_USER="${DOCKER_USER:-sd4797}"
MODE="${1:-without-newrelic}"
TARGET="${2:-import}"

if [[ "$MODE" == "with-newrelic" ]]; then
  DOCKERFILE_NAME="Dockerfile-with-NewRelic"
  TAG="withnewrelic"
else
  DOCKERFILE_NAME="Dockerfile"
  TAG="withoutnewrelic"
fi

# directory|image-name
services=(
  "dotnet|dotnet"
  "react-crud-app|react-crud-app"
  "python|python"
)

for service in "${services[@]}"; do
  dir="${service%%|*}"
  image="$DOCKER_USER/${service##*|}:$TAG"

  echo "=== Building $image from $dir using $DOCKERFILE_NAME ==="
  docker build -t "$image" -f "$dir/$DOCKERFILE_NAME" "$dir"

  if [[ "$TARGET" == "push" ]]; then
    echo "=== Pushing $image ==="
    docker push "$image"
  else
    echo "=== Importing $image into K3s containerd ==="
    docker save "$image" | sudo k3s ctr images import -
  fi
done

echo "✅ All images built and ${TARGET}ed successfully! (prefix: $DOCKER_USER, tag: $TAG)"
