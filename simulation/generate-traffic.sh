#!/bin/bash
# Generate test traffic (guide Step 3.5) so APM, Distributed Tracing, Logs and
# AI Monitoring have data. Calls go through the frontend so traces span
# frontend -> backend-api -> PostgreSQL and frontend -> ai-chatbot -> Ollama/OpenAI.
# Usage: ./generate-traffic.sh [rounds]   (default 5)
set -uo pipefail
ROUNDS="${1:-5}"

kubectl run traffic-gen --rm -i --restart=Never --image=curlimages/curl:8.10.1 --command -- sh -c "
for i in \$(seq 1 $ROUNDS); do
  echo \"--- round \$i ---\"
  curl -s -o /dev/null -w 'frontend /            %{http_code}\n' http://frontend/
  curl -s -o /dev/null -w 'backend  /health      %{http_code}\n' http://backend-api/health
  curl -s -o /dev/null -w 'frontend GET users    %{http_code}\n' http://frontend/api/v1/users
  curl -s -o /dev/null -w 'frontend POST user    %{http_code}\n' -H 'Content-Type: application/json' \
       -d \"{\\\"FirstName\\\":\\\"Test\\\",\\\"LastName\\\":\\\"User\$i\\\",\\\"Email\\\":\\\"test\$i-\$(date +%s)@example.com\\\"}\" http://frontend/api/v1/users
  curl -s -o /dev/null -w 'backend  sim-error    %{http_code}\n' http://backend-api/api/v1/users/simulate-error
  curl -s --max-time 120 -w '\nchatbot  /chat        %{http_code}\n' -H 'Content-Type: application/json' \
       -d '{\"message\":\"Give me one tip to monitor Kubernetes apps (round '\$i').\"}' http://frontend/api/chat
done
"
echo ">> Wait 2-5 minutes, then check New Relic: APM & Services, AI Monitoring, Distributed tracing, Logs."
