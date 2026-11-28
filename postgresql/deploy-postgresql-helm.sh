#!/bin/bash
set -e
cd "$(dirname "$0")"

echo "=== PostgreSQL Deployment with Bitnami Helm Chart ==="

# Create namespace
kubectl create namespace database --dry-run=client -o yaml | kubectl apply -f -

# Create ConfigMap from external init-db.sql file
echo "Creating ConfigMap for database initialization..."
kubectl create configmap postgresql-initdb \
  --from-file=init-db.sql \
  --namespace database \
  --dry-run=client -o yaml | kubectl apply -f -

# Deploy PostgreSQL. Values come from postgresql-values.yaml, which points the
# images at docker.io/bitnamilegacy (Bitnami removed free images in Sept 2025).
# Chart is pulled from Bitnami's OCI registry.
echo "Deploying PostgreSQL with Bitnami chart..."
helm upgrade --install postgresql oci://registry-1.docker.io/bitnamicharts/postgresql \
  --version 16.7.4 \
  --namespace database \
  --values postgresql-values.yaml \
  --wait \
  --timeout 10m

# Get password
export POSTGRES_PASSWORD=$(kubectl get secret --namespace database postgresql -o jsonpath="{.data.postgres-password}" | base64 --decode)

echo ""
echo "=== Testing Database Connection ==="
kubectl exec -n database postgresql-0 -- env PGPASSWORD="$POSTGRES_PASSWORD" psql -U postgres -d testdb -c "SELECT version();"

echo ""
echo "=== Checking Tables ==="
kubectl exec -n database postgresql-0 -- env PGPASSWORD="$POSTGRES_PASSWORD" psql -U postgres -d testdb -c "\dt"

echo ""
echo "=== Checking Users ==="
kubectl exec -n database postgresql-0 -- env PGPASSWORD="$POSTGRES_PASSWORD" psql -U postgres -d testdb -c "SELECT * FROM users;"

echo ""
echo "=== Connection Information ==="
echo "Host: postgresql.database.svc.cluster.local"
echo "Port: 5432"
echo "Database: testdb"
echo "Username: appuser / postgres"
echo "Password: [stored in secret 'postgresql']"

echo ""
echo "=== Deployment Status ==="
kubectl get all -n database

echo ""
echo "✅ PostgreSQL deployment completed!"
