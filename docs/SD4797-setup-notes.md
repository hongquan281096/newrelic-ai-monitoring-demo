# Monitoring with New Relic AI – Assignment (SD4797 – Ho Si Hong Quan)

Runbook for this repository. It follows the three reference guides:

1. [setup.md](setup.md) – demo project from scratch
2. [Setup_Infrastructure.docx](Setup_Infrastructure.docx) – Docker, kubectl, Helm, K3s, PostgreSQL, apps
3. [New_Relic_AI_Monitoring_Guide (Free Account).docx](New_Relic_AI_Monitoring_Guide%20(Free%20Account).docx) – New Relic bundle, agents, AI Monitoring

Base code: [LocTaRND/newrelic-ai-monitoring-demo](https://github.com/LocTaRND/newrelic-ai-monitoring-demo) (`application/` + `deployment/`).

## Environment

| Item | Value |
|---|---|
| Host | Windows 11, WSL2 (`.wslconfig`: memory=10GB) |
| Linux | Ubuntu 22.04 on WSL2, systemd enabled |
| Kubernetes | K3s `v1.30.8+k3s1` (installed by `k3s-setup/setup-k3s.sh`) |
| Database | PostgreSQL – Bitnami chart 16.7.4 (`bitnamilegacy` images) |
| LLM | Ollama `qwen2.5:0.5b` in-cluster (free, OpenAI-compatible). OpenAI can be switched in by env vars |
| Images | Built locally, imported into K3s containerd (no registry). Docker Hub push supported |
| New Relic | Free account, `nri-bundle` Helm chart, cluster name `sd4797-k3s-cluster` |

## Changes compared to the reference repo (and why)

| Change | Reason |
|---|---|
| `deployment/script.sh`: removed hard-coded Docker Hub username/password | Credentials must never be in git. The pull secret is now created only from `DOCKERHUB_USERNAME`/`DOCKERHUB_TOKEN` env vars |
| `deployment/create-secrets.sh` (new) | Generates `secrets/secrets.yaml` and `newrelic/values.yaml` from a hidden prompt. Both files are git-ignored |
| `application/script.sh`: `DOCKER_USER` env + `import` mode | No Docker Hub account needed: `docker save \| k3s ctr images import -`. `push` mode still works |
| Image prefix `taloc/` → `sd4797/`, `imagePullPolicy: IfNotPresent` | Use our own images. Locally imported images can't be pulled with `Always` |
| `application/python/app.py`: OpenAI SDK v1 + `OPENAI_BASE_URL` / `MODEL` | The old `openai==0.28` + `gpt-4` needs a paid key. The v1 client talks to Ollama (or OpenAI) and is still auto-instrumented by New Relic AI Monitoring |
| `deployment/ollama/` (new) | Free local LLM for the chatbot |
| `postgresql/postgresql-values.yaml`: `bitnamilegacy/*` images, OCI chart | Bitnami removed free `docker.io/bitnami/*` images in Sept 2025 |
| `newrelic-logging.enabled: true` | Needed for the guide's "Logs" verification step |
| `simulation/generate-traffic.sh` (new) | Generates APM / tracing / AI traffic (guide Step 3.5) |
| `.gitattributes` (`eol=lf`) | Shell scripts checked out on Windows with CRLF fail in Linux |
| `k3s-setup/setup-k3s*.sh`: check `/usr/bin/docker` | On WSL the Docker Desktop `docker` shim made the script skip installing Docker Engine |
| `nr-ebpf-agent` key in `values.yaml.sample` | `newrelic-eapm-agent` was renamed in the current `nri-bundle` chart |
| `NEW_RELIC_LOG=stdout` on ai-chatbot | Agent connection ("Reporting to: …") visible with `kubectl logs` |

## Verified result (2026-11-28)

- Node `Ready`, all pods `Running` in `default`, `database`, `newrelic`
- Agents report to New Relic: `backend-api` (.NET), `frontend` (Node.js), `ai-chatbot` (Python, `newrelic 14.3`, `openai 1.109`)
- `simulation/generate-traffic.sh 10`: users GET/POST 10/10 OK, chatbot `/chat` 10/10 OK via Ollama `qwen2.5:0.5b`,
  `simulate-error` returns 500 on purpose (error data in APM)

## Step-by-step

All commands run inside WSL Ubuntu (`wsl -d Ubuntu-22.04`), from the repo root.

### 0. WSL Ubuntu (Windows only)

```powershell
wsl --install -d Ubuntu-22.04 --location D:\WSL\Ubuntu-22.04
```

`/etc/wsl.conf`:

```ini
[boot]
systemd=true
command=mount --make-rshared /   # fixes K3s: "path / is mounted on / but it is not a shared mount" (docs/note.txt)
```

`%UserProfile%\.wslconfig`. Without the idle timeouts WSL stops the distro when no terminal is open,
so K3s and every pod die between commands (node goes `NotReady`, pods restart):

```ini
[wsl2]
memory=10GB
swap=4GB
vmIdleTimeout=-1

[general]
instanceIdleTimeout=-1
```

Keep one Ubuntu terminal open while working, and run `wsl --shutdown` after editing `.wslconfig`.

### 1. Infrastructure: Docker + K3s + Helm

```bash
cd k3s-setup && ./setup-k3s.sh && cd ..
kubectl get nodes
```

### 2. PostgreSQL

```bash
./postgresql/deploy-postgresql-helm.sh
kubectl get pods -n database
```

### 3. Free LLM (Ollama)

```bash
./deployment/ollama/setup-ollama.sh        # deploys Ollama + pulls qwen2.5:0.5b
```

### 4. Build images

```bash
./application/script.sh without-newrelic   # import into K3s
./application/script.sh with-newrelic
# with Docker Hub instead: docker login && DOCKER_USER=<hub-user> ./application/script.sh with-newrelic push
```

### 5. Deploy without New Relic (Setup_Infrastructure Step 6)

```bash
cd deployment
./create-secrets.sh                        # asks for the New Relic license key (hidden)
./script.sh apply
kubectl port-forward svc/frontend 5000:80  # http://localhost:5000 -> add user, ask AI chatbot
```

### 6. New Relic AI Monitoring (Free Account guide)

1. Sign up at newrelic.com (free) → **API Keys** → copy the **INGEST - LICENSE** key.
2. Deploy the bundle + apps with agents:

```bash
cd deployment
./script.sh delete                         # remove the no-agent version
./script-with-newrelic.sh apply force
kubectl get pods -n newrelic
kubectl get pods -n default
```

3. Generate traffic:

```bash
./simulation/generate-traffic.sh 10
```

4. Verify in New Relic: Kubernetes (cluster `sd4797-k3s-cluster`), APM & Services (`backend-api`, `ai-chatbot`, `frontend`), AI Monitoring (`ai-chatbot`), Distributed tracing, Logs, Query your data.

Useful NRQL:

```sql
SELECT count(*), average(duration) FROM LlmChatCompletionSummary WHERE appName = 'ai-chatbot' SINCE 1 hour ago TIMESERIES
SELECT request.model, response.usage.total_tokens, duration FROM LlmChatCompletionSummary SINCE 1 hour ago
SELECT count(*) FROM Transaction FACET appName SINCE 1 hour ago
```

### Switching the chatbot to OpenAI later

```bash
OPENAI_API_KEY=sk-... ./deployment/create-secrets.sh
# in deployment/app-with-newrelic/ai-app-deployment.yaml: OPENAI_BASE_URL "" and MODEL "gpt-4o-mini"
./deployment/script-with-newrelic.sh apply && kubectl rollout restart deploy/ai-chatbot
```

## Workshop labs 1-8

The [workshop kit](https://github.com/taloc0111/newrelic-ai-observability-workshop) was copied to [`../labs/`](../labs/)
and adapted (SimplCommerce &rarr; `backend-api`, SQL Server &rarr; PostgreSQL, kind &rarr; K3s, `faults.sh db-down/up`,
`02-loadgen.yaml`, `11-mcp/mcp-probe.py`). One HTML report with screenshots per lab: [`labs/index.html`](labs/index.html)
(regenerate with `python3 docs/labs/build_html.py`). Keys: `~/.nr-keys` in WSL (User key `nr-workshop-user` +
license key), never in the repo.

## Screenshots / evidence

Captured from the New Relic UI (account 8787274) after running `simulation/generate-traffic.sh`:

| # | Screenshot | What it shows |
|---|---|---|
| 1 | [01-apm-services.png](screenshots/01-apm-services.png) | APM & Services: `ai-chatbot`, `backend-api`, `frontend` reporting (response time, throughput, error rate) |
| 2 | [02-apm-ai-chatbot-summary.png](screenshots/02-apm-ai-chatbot-summary.png) | `ai-chatbot` APM summary with **AI performance impact** (latency, tokens per trace) |
| 3 | [03-ai-monitoring-ai-traces.png](screenshots/03-ai-monitoring-ai-traces.png) | AI Traces: 42 LLM traces, response time, token usage, prompts + responses |
| 4 | [04-ai-trace-detail.png](screenshots/04-ai-trace-detail.png) | One AI trace: user prompt, LLM response, total tokens, duration |
| 5 | [05-ai-monitoring-overview.png](screenshots/05-ai-monitoring-overview.png) | AI Monitoring → AI Entities |
| 6 | [06-ai-model-inventory.png](screenshots/06-ai-model-inventory.png) | Model Inventory: `qwen2.5:0.5b` – requests, avg response time, tokens |
| 7 | [07-distributed-tracing.png](screenshots/07-distributed-tracing.png) | Distributed tracing: trace groups across the 3 services |
| 8 | [08-trace-group.png](screenshots/08-trace-group.png) | `POST /api/chat` trace group (3 entities per trace) |
| 9 | [09-distributed-trace-detail.png](screenshots/09-distributed-trace-detail.png) | Entity map **frontend → ai-chatbot → ollama** + span waterfall |
| 10 | [10-kubernetes.png](screenshots/10-kubernetes.png) | Kubernetes entities, cluster `sd4797-k3s-cluster` |
| 11 | [11-kubernetes-cluster.png](screenshots/11-kubernetes-cluster.png) | Cluster overview: 100% nodes ready, 20 pods, 0 failed |
| 12 | [12-logs.png](screenshots/12-logs.png) | Logs from the cluster (newrelic-logging / Fluent Bit) |
| 13 | [13-nrql-llm-summary.png](screenshots/13-nrql-llm-summary.png) | NRQL on `LlmChatCompletionSummary`: calls, avg duration, total tokens |
| 14 | [14-nrql-transactions.png](screenshots/14-nrql-transactions.png) | NRQL: transactions per app (TIMESERIES) |
