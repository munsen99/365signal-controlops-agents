#!/usr/bin/env python3
"""Smoke-test enabled MCP servers from the live Cline configuration.

For each ENABLED server:
  * stdio            -> spawn the process, perform the MCP initialize handshake
                        over newline-delimited JSON, send tools/list, count tools.
  * sse / streamableHttp -> POST (or GET) the endpoint with an initialize
                        request and report whether a valid JSON-RPC response
                        came back. Best-effort; remote endpoints may rate-limit.

Disabled servers are reported as SKIPPED, never spawned. No credentials are
requested or stored; this script only reads the live config and talks to the
servers already configured there.

Usage:
  python3 scripts/smoke_test_mcp.py [--config PATH] [--timeout SEC]
                                     [--only NAME ...] [--skip NAME ...]
                                     [--headless] [--strict]
Exit code: 0 normally (report only), 1 with --strict if any enabled server fails.
"""
import argparse
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

INIT_REQUEST = {
    "jsonrpc": "2.0", "id": 1, "method": "initialize",
    "params": {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {"name": "controlops-smoke", "version": "1.0.0"},
    },
}


def default_config_path() -> str:
    return os.path.join(os.path.expanduser("~"), ".cline", "data", "settings",
                        "cline_mcp_settings.json")


def _reader(proc, out_q):
    try:
        for line in proc.stdout:
            out_q.put(line.decode("utf-8", "replace").rstrip("\n"))
    except Exception as exc:  # noqa: BLE001
        out_q.put("__stderr_eof__:%s" % exc)


def _resolve_command(cmd: str):
    """On Windows, bare 'npx'/'uvx' resolve to .cmd shims; Popen without a
    shell cannot exec those directly, so resolve to an absolute path first."""
    if os.name != "nt":
        return [cmd]
    for cand in (cmd, cmd + ".cmd", cmd + ".exe", cmd + ".bat"):
        found = shutil.which(cand)
        if found:
            return [found]
    return [cmd]


def test_stdio(name: str, cfg: dict, timeout: float, headless: bool):
    command = cfg.get("command")
    if not command:
        return {"status": "FAIL", "detail": "stdio server without command"}
    args = list(cfg.get("args", []))
    if headless and name in ("playwright", "chrome-devtools"):
        args.append("--headless")
    env = dict(os.environ)
    env.update(cfg.get("env", {}))
    try:
        proc = subprocess.Popen(
            _resolve_command(command) + args,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, env=env, cwd=os.getcwd())
    except OSError as exc:
        return {"status": "FAIL", "detail": "spawn error: %s" % exc}

    q: queue.Queue = queue.Queue()
    t = threading.Thread(target=_reader, args=(proc, q), daemon=True)
    t.start()

    def send(obj):
        proc.stdin.write((json.dumps(obj) + "\n").encode("utf-8"))
        proc.stdin.flush()

    def recv(want_id, deadline):
        while time.time() < deadline:
            try:
                line = q.get(timeout=1.0)
            except queue.Empty:
                if proc.poll() is not None:
                    break
                continue
            line = line.strip()
            if not line or line.startswith("__stderr_eof__"):
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue  # server log line, not JSON-RPC
            if msg.get("id") == want_id:
                return msg
        return None

    try:
        send(INIT_REQUEST)
        deadline = time.time() + timeout
        init = recv(1, deadline)
        if init is None:
            return {"status": "FAIL", "detail": "no initialize response within %ss" % timeout}
        if "error" in init:
            return {"status": "FAIL", "detail": "initialize error: %s" % init["error"]}
        info = init.get("result", {}).get("serverInfo", {})
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        tools_msg = recv(2, deadline)
        tools = []
        if isinstance(tools_msg, dict) and "result" in tools_msg:
            tools = tools_msg["result"].get("tools", [])
        server_name = info.get("name", "?")
        return {"status": "OK",
                "detail": "serverInfo=%s tools=%d%s" % (
                    server_name, len(tools),
                    "" if tools_msg is not None else " (tools/list timed out)")}
    finally:
        try:
            proc.stdin.close()
        except Exception:  # noqa: BLE001
            pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def test_url(name: str, cfg: dict, timeout: float):
    url = cfg.get("url")
    transport = cfg.get("type", "streamableHttp")
    headers = dict(cfg.get("headers", {}))
    if not url:
        return {"status": "FAIL", "detail": "URL server without url"}
    body = json.dumps(INIT_REQUEST).encode("utf-8")
    req_headers = {"Content-Type": "application/json",
                   "Accept": "application/json, text/event-stream"}
    req_headers.update(headers)
    req = urllib.request.Request(url, data=body, headers=req_headers,
                                 method="POST" if transport == "streamableHttp" else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = resp.status
            if transport == "streamableHttp":
                ctype = resp.headers.get("Content-Type", "")
                payload = resp.read(65536).decode("utf-8", "replace")
                if "text/event-stream" in ctype:
                    for line in payload.splitlines():
                        if line.startswith("data:"):
                            try:
                                msg = json.loads(line[5:].strip())
                                if msg.get("id") == 1:
                                    return {"status": "OK",
                                            "detail": "HTTP %d, initialize response received" % status}
                            except json.JSONDecodeError:
                                pass
                    return {"status": "WARN", "detail": "HTTP %d, no initialize response in first chunk" % status}
                try:
                    msg = json.loads(payload)
                    if "result" in msg or "error" in msg:
                        return {"status": "OK", "detail": "HTTP %d, JSON-RPC response received" % status}
                except json.JSONDecodeError:
                    pass
                return {"status": "WARN", "detail": "HTTP %d, unparseable body" % status}
            else:  # sse: best-effort read of the first event
                payload = resp.read(65536).decode("utf-8", "replace")
                if "event:" in payload or "data:" in payload:
                    return {"status": "OK", "detail": "SSE stream opened (HTTP %d)" % status}
                return {"status": "WARN", "detail": "HTTP %d, no SSE events in first chunk" % status}
    except urllib.error.HTTPError as exc:
        return {"status": "WARN", "detail": "HTTP %d (%s)" % (exc.code, exc.reason)}
    except Exception as exc:  # noqa: BLE001
        return {"status": "FAIL", "detail": "%s: %s" % (type(exc).__name__, exc)}


def main() -> int:
    ap = argparse.ArgumentParser(description="Smoke-test enabled MCP servers.")
    ap.add_argument("--config", default=None)
    ap.add_argument("--timeout", type=float, default=90.0)
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--skip", nargs="*", default=None)
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    path = args.config or default_config_path()
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    servers = cfg.get("mcpServers", {})

    only = set(args.only) if args.only else None
    skip = set(args.skip or [])
    rows = []
    for name in sorted(servers):
        scfg = servers[name]
        if not isinstance(scfg, dict):
            continue
        if only and name not in only:
            continue
        if name in skip:
            rows.append((name, "SKIPPED", "excluded via --skip"))
            continue
        if scfg.get("disabled"):
            rows.append((name, "SKIPPED", "disabled in live config"))
            continue
        if scfg.get("url"):
            result = test_url(name, scfg, args.timeout)
        else:
            result = test_stdio(name, scfg, args.timeout, args.headless)
        rows.append((name, result["status"], result["detail"]))
        print("[%-8s] %-20s %s" % (result["status"], name, result["detail"]), flush=True)

    ok = sum(1 for _, s, _ in rows if s == "OK")
    warn = sum(1 for _, s, _ in rows if s == "WARN")
    fail = sum(1 for _, s, _ in rows if s == "FAIL")
    skipped = sum(1 for _, s, _ in rows if s == "SKIPPED")
    print("-" * 60)
    print("summary: OK=%d WARN=%d FAIL=%d SKIPPED=%d (of %d configured)"
          % (ok, warn, fail, skipped, len(servers)))
    return 1 if (args.strict and fail) else 0


if __name__ == "__main__":
    sys.exit(main())