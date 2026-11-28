#!/usr/bin/env bash
# Fault injection for the Incident Intelligence labs, adapted from the workshop kit to the LocTaRND demo app
# (backend-api .NET + PostgreSQL on K3s). DEMO CLUSTER ONLY. Every fault has a rollback.
# Usage: bash faults.sh <db-down|db-up|500s|throw|crashloop|rollback-crashloop|imagepull|rollback-imagepull> [seconds]
#   500s and throw take an optional duration (default 150 s, one request every 2 s). Keep bursts above ~2 min so the
#   alert events stay open long enough for the issue to ACTIVATE, merge with the other condition and feed a compound alert.
#
# Mapping to the original kit (SimplCommerce + SQL Server):
#   mssql-down/up -> db-down/up  : scale the PostgreSQL StatefulSet (namespace database) to 0 / 1
#   500s          -> GET /api/v1/users/simulate-critical-error  (HTTP 500 + ERROR/CRITICAL log lines)
#   throw         -> GET /api/v1/users/simulate-error           (unhandled ApplicationException with stack trace)
set -euo pipefail
NS=default
APP=backend-api
API="${API:-http://localhost:31080}"     # backend-api NodePort (k8s-deployment-api.yaml)
case "${1:-}" in
  db-down|mssql-down)   # the API stays up but every /api/v1/users call fails with a DB exception -> 500s + error logs
    kubectl -n database scale statefulset/postgresql --replicas=0
    echo "PostgreSQL stopped. backend-api now returns 500 on every users call (loadgen keeps calling it): error-rate + error-log alert events ~3 min, one merged issue + push ~4 min." ;;
  db-up|mssql-up)
    kubectl -n database scale statefulset/postgresql --replicas=1
    kubectl -n database rollout status statefulset/postgresql --timeout=300s
    kubectl -n $NS rollout restart deploy/$APP          # drop broken DB connections from the pool
    kubectl -n $NS rollout status deploy/$APP --timeout=300s
    echo "PostgreSQL back. Issues close themselves once the signals are back under threshold." ;;
  500s)         # clean 5xx burst, app stays up
    for i in $(seq 1 $(( ${2:-150} / 2 ))); do curl -s -o /dev/null -w "%{http_code} " "$API/api/v1/users/simulate-critical-error" || true; sleep 2; done; echo ;;
  throw)        # real unhandled exception with a stack trace (Errors inbox + Lab 5 log condition)
    for i in $(seq 1 $(( ${2:-150} / 2 ))); do curl -s -o /dev/null -w "%{http_code} " "$API/api/v1/users/simulate-error" || true; sleep 2; done; echo ;;
  crashloop)    # true CrashLoopBackOff -> K8sContainerSample restartCount climbs, BackOff events
    kubectl -n $NS patch deployment/$APP --type=json -p='[{"op":"add","path":"/spec/template/spec/containers/0/command","value":["sh","-c","echo boom; exit 1"]}]'
    echo "App dies at boot; restart counter climbs." ;;
  rollback-crashloop)
    kubectl -n $NS rollout undo deployment/$APP
    kubectl -n $NS rollout status deployment/$APP --timeout=600s ;;
  imagepull)    # ImagePullBackOff -> pod never Ready, different shape from a restart loop
    kubectl -n $NS set image deployment/$APP $APP=sd4797/dotnet:does-not-exist ;;
  rollback-imagepull)
    kubectl -n $NS rollout undo deployment/$APP
    kubectl -n $NS rollout status deployment/$APP --timeout=600s ;;
  *) echo "usage: $0 <db-down|db-up|500s|throw|crashloop|rollback-crashloop|imagepull|rollback-imagepull> [seconds]"; exit 1 ;;
esac
