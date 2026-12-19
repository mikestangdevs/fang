#!/usr/bin/env python3
"""End-to-end smoke test for the fang MCP server.

Spawns `python3 integrations/mcp/fang_mcp.py` and drives it over stdio with
newline-delimited JSON-RPC 2.0. No third-party packages.

FANG_BIN selects the fang binary; it defaults to ./fang at the repo root.
"""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SERVER = os.path.join(HERE, "fang_mcp.py")
FANG_BIN = os.environ.get("FANG_BIN") or os.path.join(ROOT, "fang")
SRC = os.path.join(ROOT, "src")

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, ("  -- " + detail) if detail else ""))


class Client:
    def __init__(self, env):
        self.p = subprocess.Popen(
            [sys.executable, SERVER],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        )
        self.next_id = 0

    def send(self, obj):
        self.p.stdin.write((json.dumps(obj) + "\n").encode("utf-8"))
        self.p.stdin.flush()

    def request(self, method, params=None):
        self.next_id += 1
        msg = {"jsonrpc": "2.0", "id": self.next_id, "method": method}
        if params is not None:
            msg["params"] = params
        self.send(msg)
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError("server closed stdout; stderr: %s" % self.p.stderr.read().decode())
        resp = json.loads(line)
        assert resp.get("id") == self.next_id, "id mismatch: %r" % resp
        return resp

    def notify(self, method, params=None):
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        self.send(msg)

    def call(self, name, args):
        resp = self.request("tools/call", {"name": name, "arguments": args})
        res = resp["result"]
        text = res["content"][0]["text"]
        try:
            payload = json.loads(text)
        except ValueError:
            payload = text
        return res.get("isError", False), payload

    def close(self):
        self.p.stdin.close()
        try:
            self.p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.p.kill()
        return self.p.returncode


def main():
    env = dict(os.environ)
    env["FANG_BIN"] = FANG_BIN
    if not (os.path.isfile(FANG_BIN) and os.access(FANG_BIN, os.X_OK)):
        print("FAIL  fang binary not found/executable: %s" % FANG_BIN)
        return 1
    print("server: %s" % os.path.relpath(SERVER, ROOT))
    print("fang:   %s" % FANG_BIN)
    c = Client(env)

    # 1. initialize handshake + notifications/initialized
    r = c.request("initialize", {
        "protocolVersion": "2025-03-26",
        "capabilities": {},
        "clientInfo": {"name": "fang-smoke-test", "version": "0"},
    })
    res = r.get("result", {})
    check(
        "1 initialize handshake",
        res.get("protocolVersion") == "2025-03-26"
        and "tools" in res.get("capabilities", {})
        and res.get("serverInfo", {}).get("name") == "fang",
        json.dumps(res),
    )
    c.notify("notifications/initialized")
    r = c.request("ping")
    check("1b notifications/initialized accepted, ping replies", r.get("result") == {}, json.dumps(r))

    # 2. tools/list
    r = c.request("tools/list")
    tools = {t["name"]: t for t in r.get("result", {}).get("tools", [])}
    s = tools.get("fang_search", {}).get("inputSchema", {})
    f = tools.get("fang_files", {}).get("inputSchema", {})
    check(
        "2 tools/list schemas",
        set(tools) == {"fang_search", "fang_files"}
        and s.get("required") == ["pattern"]
        and {"pattern", "path", "fixed_strings", "ignore_case", "word_regexp", "file_type", "glob", "context", "max_results"} <= set(s.get("properties", {}))
        and {"path", "file_type", "glob", "hidden", "max_results"} <= set(f.get("properties", {})),
        "tools=%s" % sorted(tools),
    )

    # 3. fang_search on src/ for a real symbol
    is_err, p = c.call("fang_search", {"pattern": "fn new", "path": SRC, "fixed_strings": True})
    ok = (
        not is_err
        and isinstance(p, dict)
        and p.get("matches_returned", 0) > 0
        and all({"file", "line_number", "text", "submatches"} <= set(m) for m in p["matches"])
        and any("fn new" in m["text"] for m in p["matches"])
        and {"matches_returned", "truncated", "elapsed_ms"} <= set(p)
    )
    first = p["matches"][0] if isinstance(p, dict) and p.get("matches") else None
    if first:
        first = dict(first, file=os.path.relpath(first["file"], ROOT))
    check("3 fang_search finds 'fn new' in src", ok, "returned=%s first=%s" % (p.get("matches_returned") if isinstance(p, dict) else p, json.dumps(first)))

    # 3b. context + max_results truncation
    is_err, p = c.call("fang_search", {"pattern": "fn ", "path": SRC, "context": 1, "max_results": 3})
    check(
        "3b fang_search context + max_results cap",
        not is_err and p.get("matches_returned") == 3 and p.get("truncated") is True
        and any("before" in m or "after" in m for m in p["matches"]),
        "returned=%s truncated=%s" % (p.get("matches_returned"), p.get("truncated")),
    )

    # 4. no-match pattern -> empty result, not error
    is_err, p = c.call("fang_search", {"pattern": "zz_no_such_symbol_qwx_91", "path": SRC})
    check(
        "4 fang_search no match is empty, not error",
        not is_err and p.get("matches") == [] and p.get("matches_returned") == 0 and p.get("truncated") is False,
        json.dumps({k: p.get(k) for k in ("matches_returned", "truncated", "elapsed_ms")}) if isinstance(p, dict) else str(p),
    )

    # 5. invalid regex -> isError true
    is_err, p = c.call("fang_search", {"pattern": "(", "path": SRC})
    check("5 fang_search invalid regex is isError", is_err and "regex" in str(p).lower(), str(p))

    # 5b. missing path -> isError true
    is_err, p = c.call("fang_search", {"pattern": "fn", "path": os.path.join(ROOT, "no_such_dir_xyz")})
    check("5b fang_search missing path is isError", is_err and "No such file" in str(p), str(p))

    # 6. fang_files with file_type / glob
    is_err, p = c.call("fang_files", {"path": SRC, "file_type": "rattle"})
    files_t = p.get("files", []) if isinstance(p, dict) else []
    is_err2, p2 = c.call("fang_files", {"path": ROOT, "glob": "*.md"})
    files_g = p2.get("files", []) if isinstance(p2, dict) else []
    check(
        "6 fang_files file_type=rattle and glob=*.md",
        not is_err and not is_err2
        and len(files_t) > 0 and all(x.endswith(".rt") for x in files_t)
        and len(files_g) > 0 and all(x.endswith(".md") for x in files_g),
        "rattle=%d md=%d" % (len(files_t), len(files_g)),
    )

    # extra: unknown tool, missing binary error path
    r = c.request("tools/call", {"name": "nope", "arguments": {}})
    check("7 unknown tool -> JSON-RPC error", "error" in r, json.dumps(r))
    rc = c.close()
    check("8 server exits 0 on stdin EOF", rc == 0, "rc=%s" % rc)

    env2 = dict(env)
    env2["FANG_BIN"] = os.path.join(ROOT, "definitely_missing_fang")
    env2["PATH"] = ""
    c2 = Client(env2)
    c2.request("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}})
    is_err, p = c2.call("fang_search", {"pattern": "x"})
    check("9 missing fang binary -> clear isError", is_err and "FANG_BIN" in str(p), str(p))
    c2.close()

    passed = sum(1 for _, ok in results if ok)
    print("\n%d/%d checks passed" % (passed, len(results)))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
