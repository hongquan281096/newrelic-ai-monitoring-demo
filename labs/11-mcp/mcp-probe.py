#!/usr/bin/env python3
"""Lab 8 - talk to New Relic Ground Truth (MCP server) over Streamable HTTP without an IDE.

Sends the MCP handshake (initialize -> notifications/initialized), lists the tools, then calls one tool.
Auth: the User key from ~/.nr-keys as the `api-key` header (works only if an admin enabled API keys for
Ground Truth; otherwise the server answers 401/403 and you must use OAuth from an MCP client instead).

Usage:  source ~/.nr-keys && python3 mcp-probe.py [tool-name] ['{"json":"args"}']
"""
import json
import os
import sys
import urllib.error
import urllib.request

URL = os.environ.get("NR_MCP_URL", "https://mcp.newrelic.com/mcp/")
KEY = os.environ.get("NEW_RELIC_API_KEY", "")
session = None


def rpc(method, params=None, notify=False, _id=[0]):
    global session
    body = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        body["params"] = params
    if not notify:
        _id[0] += 1
        body["id"] = _id[0]
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "api-key": KEY}
    if session:
        headers["Mcp-Session-Id"] = session
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            session = r.headers.get("Mcp-Session-Id") or session
            raw = r.read().decode()
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code} on {method}: {e.read().decode(errors='replace')[:400]}")
        sys.exit(1)
    if notify or not raw.strip():
        return None
    if raw.lstrip().startswith("{"):
        return json.loads(raw)
    # text/event-stream: take the last "data:" line
    data = [l[5:].strip() for l in raw.splitlines() if l.startswith("data:")]
    return json.loads(data[-1]) if data else {"raw": raw[:400]}


init = rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                          "clientInfo": {"name": "nr-workshop-probe", "version": "1.0"}})
info = init.get("result", {}).get("serverInfo", {})
print("server:", info.get("name"), info.get("version"), "| protocol:", init.get("result", {}).get("protocolVersion"))
rpc("notifications/initialized", notify=True)

tools = rpc("tools/list", {}).get("result", {}).get("tools", [])
print(f"tools: {len(tools)}")
for t in tools:
    print(" -", t["name"], "-", (t.get("description") or "").split("\n")[0][:90])

if len(sys.argv) > 1:
    name = sys.argv[1]
    args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    print(f"\n>>> tools/call {name} {json.dumps(args)}")
    res = rpc("tools/call", {"name": name, "arguments": args})
    for c in res.get("result", {}).get("content", []):
        print(c.get("text", json.dumps(c))[:3000])
    if "error" in res:
        print("error:", res["error"])
