#!/bin/bash
# Deploy Ollama in the cluster and pull a small CPU-friendly model.
# Usage: ./setup-ollama.sh [model]     (default qwen2.5:0.5b, ~400 MB). Idempotent.
set -euo pipefail
cd "$(dirname "$0")"
MODEL="${1:-qwen2.5:0.5b}"

kubectl apply -f ollama.yaml
kubectl rollout status deploy/ollama --timeout=600s

echo "== pulling $MODEL (first time takes a few minutes) =="
kubectl exec deploy/ollama -- ollama pull "$MODEL"
kubectl exec deploy/ollama -- ollama list

echo "== smoke test (OpenAI-compatible endpoint) =="
kubectl run ollama-smoke --rm -i --restart=Never --image=curlimages/curl:8.10.1 -- \
  curl -s --max-time 120 http://ollama:11434/v1/chat/completions -H "Content-Type: application/json" \
  -d "{\"model\":\"$MODEL\",\"messages\":[{\"role\":\"user\",\"content\":\"Say hello in five words.\"}],\"max_tokens\":20}"
echo
