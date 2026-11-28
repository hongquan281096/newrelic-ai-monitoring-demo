#!/usr/bin/env python3
"""Build one self-contained HTML report per workshop lab (docs/labs/labN/index.html) plus docs/labs/index.html.

Each lab page references the screenshots that sit next to it (relative paths), so a lab folder can be copied
anywhere (e.g. the Submit Assignment folder) and still open offline. Run:  python3 build_html.py
"""
import html
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
AUTHOR = "Ho Si Hong Quan (SD4797)"
DATE = "2026-11-28"
REPO = "https://github.com/hongquan281096/newrelic-ai-monitoring-demo"
KIT = "https://github.com/taloc0111/newrelic-ai-observability-workshop"

CSS = """
:root{--bg:#f6f7f9;--card:#fff;--fg:#1d252c;--muted:#5b6770;--line:#e3e7eb;--accent:#1ce783;--accent-d:#0b8a4c;
--code:#f1f3f5;--warn:#fff5e0;--warn-b:#f0b429;--ok:#e8f8ef;--ok-b:#1ca866;--info:#eef4ff;--info-b:#3b74d6}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#11161b;--card:#1a2128;--fg:#e6ebef;--muted:#9aa7b1;
--line:#2a333c;--code:#222b33;--warn:#3a2f17;--ok:#15301f;--info:#172338}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:1080px;margin:0 auto;padding:24px 16px 64px}
header.top{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:baseline;justify-content:space-between;border-bottom:3px solid var(--accent);padding-bottom:12px;margin-bottom:20px}
header.top h1{margin:0;font-size:1.7rem}header.top .meta{color:var(--muted);font-size:.9rem}
nav.labs{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 20px}nav.labs a{padding:4px 10px;border:1px solid var(--line);border-radius:999px;
text-decoration:none;color:var(--fg);font-size:.85rem;background:var(--card)}nav.labs a.cur{background:var(--accent);border-color:var(--accent);color:#06281a;font-weight:600}
section{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px 20px;margin:0 0 16px}
section h2{margin:0 0 10px;font-size:1.2rem}h3{font-size:1rem;margin:16px 0 6px}
.status{display:inline-block;padding:2px 10px;border-radius:999px;font-size:.8rem;font-weight:600;background:var(--ok);color:var(--ok-b);border:1px solid var(--ok-b)}
.status.partial{background:var(--warn);color:#9a6a00;border-color:var(--warn-b)}
table{border-collapse:collapse;width:100%;font-size:.92rem}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{color:var(--muted);font-weight:600}code,pre{font-family:ui-monospace,Consolas,monospace;font-size:.85rem}
code{background:var(--code);padding:1px 5px;border-radius:4px}pre{background:var(--code);padding:12px;border-radius:8px;overflow-x:auto;white-space:pre-wrap;word-break:break-word}
.note{border-left:4px solid var(--info-b);background:var(--info);padding:10px 14px;border-radius:6px;margin:10px 0}
.note.warn{border-color:var(--warn-b);background:var(--warn)}.note.ok{border-color:var(--ok-b);background:var(--ok)}
figure{margin:14px 0 22px}figure img{width:100%;height:auto;border:1px solid var(--line);border-radius:8px;display:block;cursor:zoom-in}
figcaption{color:var(--muted);font-size:.88rem;margin-top:6px}figcaption b{color:var(--fg)}
ul,ol{padding-left:22px;margin:6px 0}li{margin:3px 0}a{color:var(--info-b)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}.card{border:1px solid var(--line);border-radius:10px;padding:14px;background:var(--card);text-decoration:none;color:var(--fg)}
.card h3{margin:0 0 4px}.card p{margin:0;color:var(--muted);font-size:.88rem}
footer{color:var(--muted);font-size:.82rem;margin-top:28px;text-align:center}
"""

LABS = [
 dict(n=1, title="Alerting as code: fixed threshold and baseline", status="done",
  goal="Create the two generations of detection New Relic offers on day one - a fixed 5 % error-rate threshold and a baseline (anomaly) condition - from a script, so they can live in a repo. Kit: <code>labs/04-alerts</code>.",
  done=[
   "Ran <code>labs/04-alerts/create-alert-policy.sh</code> (NerdGraph, User key from <code>~/.nr-keys</code>): policy <b>nr-workshop</b> (id <code>8403164</code>, <code>PER_CONDITION_AND_TARGET</code>).",
   "Condition <b>backend-api error rate &gt; 5%</b> (id <code>70245004</code>) - static, 60 s window on an <b>EVENT_TIMER</b>, critical above 5 for 1 min, loss of signal 3 min opens an event and closes it when data is back.",
   "Condition <b>backend-api response time anomaly</b> (id <code>70245006</code>) - baseline, <code>UPPER_ONLY</code>, 3 standard deviations for 5 minutes.",
   "UI step the script cannot do: policy <b>Settings &rarr; Correlate and suppress noise</b> ticked and saved (needed for Lab 3/5 correlation).",
   "Opened the static condition and <b>View as code</b> (NerdGraph mutation / Terraform preview).",
   "Exercise: <b>Alert Coverage Gaps</b> (Beta) - 3 APM entities, 33 % covered; <code>ai-chatbot</code> and <code>frontend</code> are the gaps."],
  cmds="source ~/.nr-keys\nbash labs/04-alerts/create-alert-policy.sh\n# -> created policy nr-workshop id=8403164\n# -> created backend-api error rate > 5% id 70245004\n# -> created backend-api response time anomaly id 70245006",
  adapt="Kit targets <code>SimplCommerce</code>; here the NRQL uses <code>appName = 'backend-api'</code> (the .NET API of the LocTaRND demo). A <code>loadgen</code> deployment (<code>labs/02-loadgen.yaml</code>) gives steady traffic so the error-rate percentage is meaningful and the baseline can learn.",
  shots=[
   ("01-policy-conditions.png","Policy nr-workshop (id 8403164) with the two NRQL conditions created by the script: static error rate and baseline response time."),
   ("02-policy-correlate.png","Policy Settings: <b>Correlate and suppress noise</b> ticked, issue preference stays “One issue per condition and signal”. NerdGraph-created policies have it off."),
   ("03-condition-error-rate.png","The fixed condition: query on Transaction, 1 min window, <b>Event timer</b>, signal lost after 3 min opens a “lost signal” event and closes all events."),
   ("04-view-as-code.png","View as code &rarr; Create with NerdGraph: the same mutation the script sent (EVENT_TIMER, expiration 180 s, threshold 5 CRITICAL)."),
   ("05-coverage-gaps.png","Alert Coverage Gaps (Beta): services reporting data without a condition - ai-chatbot and frontend; backend-api is covered by Lab 1.")],
  notes=["A <b>policy</b> groups conditions and is what the Lab 2 workflow filters on.",
   "The baseline needs hours of history before it says anything; the fixed condition is what fires in Labs 2, 3 and 5.",
   "Same objects three ways: UI form, NerdGraph script (used here) or Terraform."]),

 dict(n=2, title="Workflow: issue to push notification", status="done",
  goal="Route issues to people before the outage: destination (where) &rarr; channel (what) &rarr; workflow (when), then prove it with a burst of HTTP 500s. Kit: <code>labs/05-workflow</code>.",
  done=[
   "Ran <code>create-workflow.sh sd4797-nr-workshop-24355</code>: destination <b>nr-workshop-ntfy</b> (webhook <code>https://ntfy.sh</code>), channel with the Handlebars payload template, workflow filtered on <code>labels.policyIds = 8403164</code>, triggers ACTIVATED + CLOSED.",
   "Subscribed to <code>https://ntfy.sh/sd4797-nr-workshop-24355</code> in the browser.",
   "Fired <code>faults.sh 500s</code> (150 s, one call every 2 s to <code>/api/v1/users/simulate-critical-error</code>)."],
  cmds="bash labs/05-workflow/create-workflow.sh sd4797-nr-workshop-24355\nbash labs/06-faults/faults.sh 500s      # 11:33:16 -> 11:35:46 (local, UTC+7)\nbash labs/06-faults/verify-issues.sh ALL",
  timeline=[("11:33:16","burst of 500s starts"),("11:36","issue <code>2cbeee6b</code> CREATED then ACTIVATED - push <b>New Relic CRITICAL issue ACTIVATED</b>"),
            ("11:38","error rate back under 5 % &rarr; issue CLOSED - push <b>CLOSED</b> (auto-close, nobody touched New Relic)")],
  adapt="<code>faults.sh 500s</code> rewritten for the demo app: calls <code>backend-api</code> on its NodePort <code>localhost:31080</code> instead of SimplCommerce's <code>/api/demo/status/500</code>.",
  shots=[
   ("01-workflow.png","Workflow nr-workshop-ntfy: filter Policy = nr-workshop [8403164], “Always send notifications”."),
   ("02-issue-page.png","The issue opened by the burst: CRITICAL, activated 4:36am, closed 4:38am (UTC), 1 alert event from <i>backend-api error rate &gt; 5%</i>, policy nr-workshop."),
   ("03-ntfy-push.png","The push on ntfy: title “New Relic CRITICAL issue ACTIVATED”, issue id, policy, entity and the issue URL rendered from the channel template.")],
  notes=["The workflow routes <b>issues</b>, not alert events - once correlation exists one burst gives one push (proved in Lab 5).",
   "Debug a missing push with <code>SELECT trigger, status, payload FROM NrAiNotification SINCE 1 hour ago</code>.",
   "Workflows do not run code; the “act” step lives behind the webhook target."]),

 dict(n=3, title="Incident Intelligence: fault, correlate, explain, auto-close", status="done",
  goal="One fault - the database goes away - and watch New Relic turn it into an issue with context, then close it by itself after the rollback. Kit: <code>labs/06-faults</code>.",
  done=[
   "Fault: <code>faults.sh db-down</code> = PostgreSQL StatefulSet scaled to 0 (the kit's <code>mssql-down</code>).",
   "Read the issue: overview, alert event chart, timeline, impacted entities map, Potential causes tab.",
   "Errors inbox of backend-api, Logs (logs-in-context) to find the real cause.",
   "Rollback: <code>faults.sh db-up</code> + <code>record-deployment.sh v1-rollback</code> (change-tracking marker), then waited for the auto-close."],
  cmds="bash labs/06-faults/faults.sh db-down                      # 11:39:27\nbash labs/06-faults/verify-issues.sh\nbash labs/06-faults/faults.sh db-up                        # 11:51:07\nbash labs/06-faults/record-deployment.sh v1-rollback \"postgresql restored\"\nbash labs/06-faults/verify-issues.sh ALL                   # issue CLOSED",
  timeline=[("11:39:27","PostgreSQL scaled to 0; loadgen starts receiving HTTP 500/503"),("11:40","Kubernetes: liveness/startup probe <i>Unhealthy</i> (503), backend-api restarts"),
            ("11:42","alert event opened on <i>backend-api error rate &gt; 5%</i> (error rate ~90 %)"),("11:43","issue <code>86515f25</code> ACTIVATED - push ACTIVATED"),
            ("11:51:07","rollback: PostgreSQL back, API restarted"),("11:52","deployment marker <b>v1-rollback</b> recorded"),("11:54-11:55","issue CLOSED automatically - push CLOSED")],
  adapt="Different from the kit: SimplCommerce crashes without SQL Server, so its issue comes from <i>loss of signal</i>. The LocTaRND API stays up and answers 500/503 on every users call, so the <b>error-rate threshold</b> opens the event - and the agent sees the database errors (logs-in-context: <i>Health check npgsql … Unhealthy</i>).",
  shots=[
   ("01-issues-active.png","Issues &amp; Activity: one active CRITICAL issue on backend-api, 1 event."),
   ("02-issue-overview.png","Issue page during the outage. The AI summary panel says the account does not use Response Intelligence yet (preview, paid plan) - see Lab 4."),
   ("03-issue-alert-event-chart.png","Alert event chart: the Lab 2 burst (~28 %) and then ~90 % error rate while PostgreSQL is down; entity backend-api with its Kubernetes tags."),
   ("04-issue-timeline.png","Timeline + <b>Impacted entities</b> map: frontend &rarr; backend-api (red) &rarr; a dashed, uninstrumented database node. No agent in the DB pod, no signal from it."),
   ("05-potential-causes.png","Potential causes tab: needs the causal-analysis preview, not available on this account - the same “no root cause” point the guide makes."),
   ("06-errors-inbox.png","Errors inbox of backend-api: error groups <b>503</b> (277, the outage) and <b>500</b> (the Lab 2 burst); error rate chart near 100 % during the outage."),
   ("07-logs-db-errors.png","Logs (agent logs-in-context): 643 ERROR lines - <i>Health check npgsql with status Unhealthy</i>. The cause is in the logs, not in the issue."),
   ("09-apm-deployment-marker.png","APM backend-api activity stream: Critical Issue Activated 4:43 &rarr; Rolling Deployment v1-rollback 4:52 &rarr; Critical Issue Closed 4:54 (UTC)."),
   ("08-ntfy-activated-closed.png","ntfy: ACTIVATED/CLOSED pairs for the Lab 2 burst and the Lab 3 outage.")],
  notes=["<b>CLOSED means the condition's signal recovered</b>, not “system healthy” - always verify with a health check.",
   "Without the Lab 1 condition the outage would only produce Kubernetes events: no issue, no push.",
   "An AI can only point where there is data: the database itself has no agent, so nothing names it as the root cause."]),

 dict(n=4, title="New Relic AI", status="done",
  goal="Natural language in, NRQL out - and learn to read (and doubt) what comes out. Kit: <code>labs/07-nrai/prompts.md</code>, <code>nrql-cheatsheet.md</code>.",
  done=[
   "Started the free <b>Advanced Compute - 30 Day Trial</b> (Administration &rarr; Previews &amp; Trials) - Feature Control then shows <b>New Relic AI: On for all accounts</b>.",
   "Ask AI prompt 1 (error logs of namespace) &rarr; <i>“Sorry, I couldn't answer your question”</i>.",
   "Ask AI prompt 3 (transactions with the highest error rate) &rarr; correct NRQL on <code>Transaction</code>, table result, event types considered listed.",
   "Ask AI prompt 6 (write an alert condition) &rarr; no NRQL, the <b>alert recommendations</b> tool (response time, throughput, error rate + Add alerts).",
   "<b>Explain this error</b> from a log line (Logs &rarr; ERROR line &rarr; Explain this error) &rarr; summary + next steps.",
   "Response Intelligence (AI summary on the issue) and causal analysis: require previews that are only offered on paid plans."],
  adapt="The Errors inbox door to “Explain this error” has no stack trace here (the API's middleware turns exceptions into HTTP 500, the agent records status codes), so the log-line door was used - the log carries <code>error.class</code> and <code>error.stack</code>.",
  shots=[
   ("01-trial-available.png","Previews &amp; Trials: Advanced Compute - 30 Day Trial, status Available (before)."),
   ("02-trial-active.png","After Join trial: Advanced Compute - 30 Day Trial <b>Active</b>."),
   ("02-feature-control.png","Feature Control: New Relic AI and New Relic MCP Server <b>On for all accounts</b>."),
   ("04-askai-error-logs.png","Prompt 1 “Show error logs from the Kubernetes namespace default in the last hour” &rarr; “Sorry, I couldn't answer your question.” A plausible prompt can fail."),
   ("08b-askai-error-rate-result.png","Prompt 3: table of transactions by error rate (the simulate-* endpoints at 100 %)."),
   ("08-askai-error-rate-transactions.png","Prompt 3: the generated NRQL (FROM Transaction … FACET name ORDER BY 'Error Rate') and the event types it considered (Transaction, Span, TransactionError)."),
   ("07-askai-alert-recommendation.png","Prompt 6: instead of NRQL, alert recommendations for backend-api (response time, throughput, error rate) with an <b>Add alerts</b> button - same engine as Alert Coverage Gaps."),
   ("06-explain-this-error.png","Explain this error on a log line: summary of the System.ApplicationException in UsersController.SimulateError and next steps."),
   ("05-errors-inbox-no-stacktrace.png","Errors inbox 500 group: “No stack trace” - why the log-line door was used."),
   ("03-previews-paid-only.png","Previews tab: “Switch to a paid plan” - Response Intelligence / causal analysis previews are not available on a free account.")],
  notes=["1 of 3 prompts failed outright; check every generated query against the UI before quoting a number.",
   "The useful part is the draft query and the list of event types it considered.",
   "Each answer costs Advanced Compute units (Administration &rarr; Consumption Management)."]),

 dict(n=5, title="Detection as code: NRQL condition on logs (+ compound alert)", status="done",
  goal="Gen 3 detection: alert on anything you can express in NRQL - error logs - prove it fires and correlates; then declare a compound alert up front. Kit: <code>labs/08-log-condition</code>.",
  done=[
   "<code>create-log-condition.sh</code> &rarr; <b>backend-api error-log spike</b> (id <code>70245210</code>): <code>SELECT count(*) FROM Log WHERE entity.name = 'backend-api' AND level = 'ERROR' FACET entity.guid</code>, EVENT_TIMER, &gt; 5 per minute, loss of signal 4 min.",
   "Ran the NRQL in the query builder first (TIMESERIES 1 minute).",
   "Compound alert (UI): <b>backend-api compound: errors + error logs</b>, a = error rate, b = error-log spike, expression <code>a AND b</code>, 1 minute, policy nr-workshop.",
   "Fired <code>faults.sh throw</code> (150 s of <code>/api/v1/users/simulate-error</code>, real exceptions with stack traces)."],
  cmds="bash labs/08-log-condition/create-log-condition.sh   # created backend-api error-log spike id 70245210\nbash labs/06-faults/faults.sh throw                    # 12:00:29 -> 12:03:00\nbash labs/06-faults/verify-issues.sh",
  timeline=[("12:00:29","throw burst starts (~110-120 ERROR log lines/min)"),("12:02:50","3 alert events: error-log spike, error rate, compound"),
            ("12:03-12:05","Incident Intelligence <b>merges</b> error rate + error-log spike into one issue (<code>incidents: 2</code>); the compound alert has its own issue"),
            ("12:03","pushes: one ACTIVATED for the merged issue, one for the compound issue"),
            ("12:06 / 12:07","compound issue CLOSED (error rate dropped, so a AND b is false), then the merged issue CLOSED (log event closed by loss of signal) - one CLOSED push each")],
  adapt="Correlation matched the global decision <b>“Same k8s Deployment”</b> (both events carry the backend-api Kubernetes deployment) rather than the guide's “Same New Relic Target ID” - same outcome: one issue.",
  shots=[
   ("01-log-condition.png","Condition backend-api error-log spike: NRQL on Log faceted by entity.guid, event timer, signal lost after 4 minutes closes events."),
   ("04-nrql-error-logs.png","The condition NRQL in the query builder (TIMESERIES 1 minute): the DB outage (Lab 3) and the throw burst peaking at ~120 lines/min."),
   ("02-compound-alert-form.png","Compound alert form: “a” error rate, “b” error-log spike, expression <code>a AND b</code>, 1 minute, policy nr-workshop."),
   ("03-compound-alert-saved.png","Compound alert saved: components a/b, event creation logic a AND b."),
   ("05-issues-merged-and-compound.png","Issues &amp; Activity after the burst: the merged issue on backend-api (<b>2 events</b>) and “Compound alert: backend-api compound…” (1 event)."),
   ("06-merged-issue-2-events.png","The merged issue: Alert events (2) - error rate (closed) and error-log spike (open) under one issue."),
   ("07-decisions.png","Alerts &rarr; Decisions: the global correlation rules; “Same k8s Deployment” shows the correlation."),
   ("08-ntfy-merged-and-compound.png","ntfy: one ACTIVATED + one CLOSED push for the merged issue (error-log spike) and for the compound alert - 2 alert events, 1 push, thanks to correlation.")],
  notes=["Two copies of each log line exist: agent logs-in-context (<code>level</code>, <code>entity.guid</code>) and Fluent Bit (no level, no entity). Facet by <code>entity.guid</code> so the event lands on the APM entity and can correlate.",
   "EVENT_TIMER, not EVENT_FLOW, for bursty data; only loss of signal closes a <code>count(*)</code> event.",
   "Decisions = AI merging after the fact; a compound alert = you declaring the combination up front (deterministic)."]),

 dict(n=6, title="NRQL Predictions and predictive alerting", status="partial",
  goal="Forecast a series with NRQL <code>PREDICT</code> and create a predictive alert condition. Kit: <code>labs/09-predictions</code>.",
  done=[
   "Query A1-style: request count of backend-api per 2 minutes with <code>PREDICT</code> (dashed forecast).",
   "Query A3-style capacity trend: PostgreSQL container working set <code>PREDICT BY 30 minutes</code>.",
   "<code>create-predictive-condition.sh</code> &rarr; <b>backend-api throughput predicted low</b> (id <code>70245377</code>, <code>prediction: {predictBy: 3600}</code> accepted by NerdGraph).",
   "Proof attempt: <code>kubectl scale deploy/loadgen --replicas=0</code> at 12:15:58 - throughput fell from ~62 to 3-4 rpm (health checks only), well under the threshold of 10 - but <b>no alert event opened in 12 minutes</b>.",
   "Diagnosis: <code>SELECT count(*) FROM NrAiSignal WHERE conditionId IN (70245004, 70245377) SINCE 20 minutes ago FACET conditionId</code> &rarr; 17 signals for the Lab 1 condition, <b>none</b> for the predictive one: the condition is not evaluated at all on this account.",
   "Cleanup (guide step 5): loadgen back to 1 at 12:28:25, condition disabled through NerdGraph (<code>disable-condition.graphql</code>)."],
  cmds="bash labs/09-predictions/create-predictive-condition.sh   # created ... id 70245377\nkubectl scale deploy/loadgen --replicas=0                # 12:15:58\nbash labs/06-faults/verify-issues.sh                     # nothing after 12 min\n# NrAiSignal: 0 rows for conditionId 70245377\nkubectl scale deploy/loadgen --replicas=1                # 12:28:25\npython3 lib/nerdgraph.py 09-predictions/disable-condition.graphql accountId=8787274 id=70245377",
  adapt="<b>PREDICT queries: done.</b> They ran with ~50 minutes of history (loadgen started 11:28) instead of the recommended 3-4 hours, so the windows are shorter. <b>Predictive alerting: not available on this free account.</b> The docs require the <i>Predictive Alerts</i> preview (Administration &rarr; Previews &amp; Trials); on this account the Previews tab only says “Switch to a paid plan” (Lab 4, figure 4.10). NerdGraph accepts the condition with its <code>prediction</code> block, but the evaluation engine produces no signal for it - the guide's course account (paid) did not have this limit.",
  shots=[
   ("01-predict-throughput.png","PREDICT on backend-api throughput: solid history, dashed forecast after the last bucket. No trend in the history &rarr; flat forecast."),
   ("02-predict-postgres-memory.png","PREDICT BY 30 minutes on PostgreSQL memory: the gap is the Lab 3 outage; the forecast extrapolates the slight downward trend after the restart."),
   ("04-predictive-thresholds.png","The predictive condition created by the script: static “below 10 for 5 minutes” <b>and</b> “Predicted signal looking ahead 1 hour is below 10”."),
   ("03-predictive-condition.png","Its signal history stays empty (“No signal data”) - the condition is not evaluated on a free account without the Predictive Alerts preview.")],
  notes=["PREDICT queries work on every plan (Core CCUs); predictive <b>alerting</b> needs the preview, which a free account cannot enable.",
   "PREDICT extrapolates a trend; it does not invent one.",
   "Predictive alerting buys time on gradual trends (memory, disk, slow decay), not on step changes like an outage.",
   "Keep the predictive condition disabled during the Lab 3 demo: quiet periods make it open “Predicted” events."]),

 dict(n=7, title="AI Monitoring for an LLM service", status="done",
  goal="Observability <i>for</i> AI: every LLM call recorded with model, tokens, latency, prompt and response. Kit: <code>labs/10-ai-monitoring</code>.",
  done=[
   "Service <b>ai-chatbot</b> (Flask + official OpenAI Python SDK v1) - the equivalent of the kit's <code>ai-descgen</code> - pointed at <b>Ollama qwen2.5:0.5b</b> running in the cluster (<code>OPENAI_BASE_URL=http://ollama:11434/v1</code>, free, no key).",
   "New Relic Python agent with <code>NEW_RELIC_AI_MONITORING_ENABLED=true</code> and <code>RECORD_CONTENT_ENABLED=true</code>.",
   "Traffic: frontend <code>/api/chat</code> &rarr; ai-chatbot &rarr; Ollama (generate-traffic.sh and the loadgen)."],
  cmds="bash deployment/ollama/setup-ollama.sh          # Ollama + qwen2.5:0.5b\nbash application/script.sh with-newrelic        # build + import images\nbash deployment/script-with-newrelic.sh apply force\nbash simulation/generate-traffic.sh 15",
  adapt="Uses the LocTaRND <code>application/python</code> chatbot (adapted to the OpenAI v1 SDK + configurable base URL) instead of the kit's FastAPI ai-descgen; same agent, same events (<code>LlmChatCompletionSummary</code>, <code>LlmChatCompletionMessage</code>).",
  shots=[
   ("02-ai-traces.png","APM &rarr; ai-chatbot &rarr; AI Traces: 42 traces, response time, token usage per trace (183 p99), 0 % errors, one row per call with request and response."),
   ("03-ai-trace-detail.png","One AI trace: user input, model response, 103 total tokens, 1.5 s."),
   ("04-model-inventory.png","AI Monitoring &rarr; Model Inventory: qwen2.5:0.5b - 42 requests, 2.95 s average, 172 tokens/completion, 0 % errors."),
   ("01-apm-ai-chatbot-summary.png","APM summary of ai-chatbot with the <b>AI performance impact</b> panel (latency, tokens)."),
   ("05-llm-span-in-trace.png","Distributed trace of POST /api/chat: frontend &rarr; ai-chatbot &rarr; ollama, the LLM call as a span."),
   ("06-nrql-llm-summary.png","NRQL: <code>SELECT count(*), average(duration), sum(response.usage.total_tokens) FROM LlmChatCompletionSummary FACET appName, request.model</code>.")],
  notes=["Any OpenAI-compatible backend drops in by changing <code>OPENAI_BASE_URL</code> and <code>MODEL</code>.",
   "A 0.5B model answers confidently and often wrongly - reading the prompts/answers in AI Traces is the point.",
   "“Use AI to run ops, and observability to run AI.”"]),

 dict(n=8, title="Ground Truth - the New Relic MCP server", status="done",
  goal="The agentic pillar: an MCP client calls New Relic tools (NRQL, issues, logs, errors). Kit: <code>labs/11-mcp</code>.",
  done=[
   "Feature Control shows <b>New Relic MCP Server: On for all accounts</b> on this account (the course account could not run it).",
   "Wrote <code>labs/11-mcp/mcp-probe.py</code>: a 100-line MCP client over Streamable HTTP (initialize &rarr; notifications/initialized &rarr; tools/list &rarr; tools/call), <code>api-key</code> header = the User key from <code>~/.nr-keys</code>.",
   "Server <b>NewRelic Server 4.0.11</b>, protocol 2025-06-18, <b>37 tools</b>.",
   "Asked the lab questions through the tools (session saved in <code>mcp-session.txt</code>, shown below)."],
  cmds="source ~/.nr-keys\npython3 labs/11-mcp/mcp-probe.py                                   # handshake + tools/list\npython3 labs/11-mcp/mcp-probe.py execute_nrql_query '{\"account_id\": 8787274, \"nrql_query\": \"...\"}'",
  adapt="An IDE client (VS Code / Claude Code) would use OAuth; the probe uses the API-key header instead, which works for most tools. <code>natural_language_to_nrql_query</code> answered <b>403 - requires OAuth</b>, as the guide warns (“some tools are OAuth-only”).",
  shots=[("01-feature-control-mcp-on.png","Administration &rarr; Feature Control: New Relic MCP Server and New Relic AI On for all accounts.")],
  textfile="mcp-session.txt",
  notes=["The agent (or script) chooses the tool calls - read the NRQL it ran before trusting the number, same rule as Lab 4.",
   "Tool calls run with the key owner's permissions; most tools bill Core CCUs, the ones that call New Relic AI bill Advanced CCUs.",
   "Q4/Q5 show the value: error classes (503 ×334, 500 ×247) and ERROR log messages (transient DB failure, simulated error) answer “why did backend-api fail” without opening the UI."]),
]


def esc(s):
    return html.escape(s, quote=True)


def nav(cur):
    items = ['<a href="../index.html">Overview</a>'] + [
        f'<a href="../lab{l["n"]}/index.html" class="{"cur" if l["n"] == cur else ""}">Lab {l["n"]}</a>' for l in LABS]
    return '<nav class="labs">' + "".join(items) + "</nav>"


def page(title, body, cur=None, root=False):
    navhtml = nav(cur) if not root else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><style>{CSS}</style></head><body><div class="wrap">
<header class="top"><h1>{esc(title)}</h1><div class="meta">{AUTHOR} · {DATE}</div></header>{navhtml}{body}
<footer>New Relic AI-Powered Observability workshop - <a href="{KIT}">lab kit</a> run against the LocTaRND demo app · repo <a href="{REPO}">{REPO}</a></footer>
</div><script>document.querySelectorAll('figure img').forEach(i=>i.addEventListener('click',()=>window.open(i.src,'_blank')))</script></body></html>"""


def lab_page(l):
    folder = os.path.join(HERE, f"lab{l['n']}")
    parts = []
    st = '<span class="status">Done</span>' if l["status"] == "done" else '<span class="status partial">Partial</span>'
    parts.append(f'<section><h2>Goal {st}</h2><p>{l["goal"]}</p></section>')
    parts.append('<section><h2>What was done</h2><ol>' + "".join(f"<li>{d}</li>" for d in l["done"]) + "</ol>")
    if l.get("cmds"):
        parts.append(f'<h3>Commands (WSL, repo <code>labs/</code>)</h3><pre>{esc(l["cmds"])}</pre>')
    parts.append("</section>")
    if l.get("timeline"):
        rows = "".join(f"<tr><td><code>{t}</code></td><td>{e}</td></tr>" for t, e in l["timeline"])
        parts.append(f'<section><h2>Timeline (local time, UTC+7)</h2><table><tr><th>Time</th><th>Event</th></tr>{rows}</table></section>')
    if l.get("adapt"):
        parts.append(f'<section><h2>Adaptation to this environment</h2><div class="note warn">{l["adapt"]}</div></section>')
    figs = []
    for i, (f, cap) in enumerate(l["shots"], 1):
        if not os.path.exists(os.path.join(folder, f)):
            print("  missing", l["n"], f)
            continue
        figs.append(f'<figure><img src="{f}" alt="{esc(re.sub("<[^>]+>", "", cap))}" loading="lazy"><figcaption><b>Figure {l["n"]}.{i}</b> - {cap}</figcaption></figure>')
    parts.append('<section><h2>Screenshots</h2>' + "".join(figs) + "</section>")
    if l.get("textfile"):
        txt = open(os.path.join(folder, l["textfile"]), encoding="utf-8").read()
        parts.append(f'<section><h2>MCP session output (<code>{l["textfile"]}</code>)</h2><pre>{esc(txt)}</pre></section>')
    parts.append('<section><h2>Observations</h2><ul>' + "".join(f"<li>{x}</li>" for x in l["notes"]) + "</ul></section>")
    out = page(f"Lab {l['n']} - {l['title']}", "".join(parts), cur=l["n"])
    open(os.path.join(folder, "index.html"), "w", encoding="utf-8").write(out)
    print("wrote", os.path.relpath(os.path.join(folder, "index.html"), HERE), len(figs), "figures")


def index_page():
    cards = "".join(
        f'<a class="card" href="lab{l["n"]}/index.html"><h3>Lab {l["n"]}</h3><p>{esc(l["title"])}</p></a>' for l in LABS)
    body = f"""<section><h2>About</h2><p>The 8 labs of the <a href="{KIT}">New Relic AI-Powered Observability workshop</a>,
run on the LocTaRND demo application (backend-api .NET, frontend Node.js, ai-chatbot Python, PostgreSQL) deployed on K3s in WSL2,
monitored by a free New Relic account (Advanced Compute 30-day trial for Lab 4). The kit's scripts were copied to <code>labs/</code>
in the repo and adapted (SimplCommerce &rarr; backend-api, SQL Server &rarr; PostgreSQL, kind &rarr; K3s).</p>
<table><tr><th>Kit</th><th>This run</th></tr>
<tr><td>SimplCommerce (.NET 8 + SQL Server) on kind</td><td>LocTaRND backend-api (.NET 8) + PostgreSQL on K3s (WSL2 Ubuntu 22.04)</td></tr>
<tr><td><code>/api/demo/status/500</code>, <code>/api/demo/throw</code></td><td><code>/api/v1/users/simulate-critical-error</code>, <code>/api/v1/users/simulate-error</code></td></tr>
<tr><td><code>faults.sh mssql-down/up</code></td><td><code>faults.sh db-down/up</code> (PostgreSQL StatefulSet 0/1)</td></tr>
<tr><td>ai-descgen (FastAPI)</td><td>ai-chatbot (Flask), same OpenAI SDK + Ollama qwen2.5:0.5b + Python agent</td></tr></table></section>
<section><h2>Labs</h2><div class="grid">{cards}</div></section>"""
    open(os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(page("New Relic AI Observability - Labs 1-8", body, root=True))
    print("wrote index.html")


if __name__ == "__main__":
    for l in LABS:
        lab_page(l)
    index_page()
