#!/usr/bin/env python3
"""fang MCP server: zero-dependency stdio MCP server exposing fang search.

Pure Python 3 standard library. Speaks MCP JSON-RPC 2.0 over stdio using
newline-delimited JSON (MCP 2024-11-05 / 2025-03-26 stdio transport).

The fang binary is located via the FANG_BIN environment variable, falling
back to `fng` on PATH, then `fang` (older installs).
"""

import json
import os
import shutil
import subprocess
import sys
import time

SERVER_NAME = "fang"
SERVER_VERSION = "0.2.3"
SUPPORTED_PROTOCOLS = ("2024-11-05", "2025-03-26", "2025-06-18")
DEFAULT_PROTOCOL = "2025-03-26"

TIMEOUT_S = float(os.environ.get("FANG_MCP_TIMEOUT", "30"))
MAX_OUTPUT_BYTES = 64 * 1024 * 1024
MAX_LINE_CHARS = 500

SEARCH_DEFAULT_MAX = 100
SEARCH_CAP = 500
FILES_DEFAULT_MAX = 200
FILES_CAP = 1000


class ToolError(Exception):
    """An error reported back to the client as isError: true."""


def find_fang():
    env_bin = os.environ.get("FANG_BIN")
    if env_bin:
        if os.path.isfile(env_bin) and os.access(env_bin, os.X_OK):
            return env_bin
        raise ToolError(
            "FANG_BIN is set to %r but that is not an executable file" % env_bin
        )
    for name in ("fng", "fang"):
        found = shutil.which(name)
        if found:
            return found
    raise ToolError(
        "fang binary not found: set FANG_BIN to the fng executable or put 'fng' on PATH"
    )


def _as_bool(args, name):
    v = args.get(name, False)
    if v is None:
        return False
    if isinstance(v, bool):
        return v
    raise ToolError("parameter %r must be a boolean" % name)


def _as_str(args, name, default=None, required=False):
    if name not in args or args[name] is None:
        if required:
            raise ToolError("missing required parameter %r" % name)
        return default
    v = args[name]
    if not isinstance(v, str):
        raise ToolError("parameter %r must be a string" % name)
    if "\x00" in v:
        raise ToolError("parameter %r must not contain NUL bytes" % name)
    return v


def _as_int(args, name, default, minimum, maximum):
    if name not in args or args[name] is None:
        return default
    v = args[name]
    if isinstance(v, bool) or not isinstance(v, int):
        if isinstance(v, float) and v.is_integer():
            v = int(v)
        else:
            raise ToolError("parameter %r must be an integer" % name)
    if v < minimum:
        raise ToolError("parameter %r must be >= %d" % (name, minimum))
    return min(v, maximum)


def run_fang(argv):
    """Run fang with an argv list (never through a shell). Returns (rc, stdout, stderr)."""
    try:
        proc = subprocess.run(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=TIMEOUT_S,
            shell=False,
        )
    except subprocess.TimeoutExpired:
        raise ToolError("fang timed out after %g seconds" % TIMEOUT_S)
    except FileNotFoundError:
        raise ToolError("fang binary not found or not executable: %r" % argv[0])
    except OSError as e:
        raise ToolError("could not run fang: %s" % e)
    out = proc.stdout[:MAX_OUTPUT_BYTES].decode("utf-8", "replace")
    err = proc.stderr.decode("utf-8", "replace").strip()
    return proc.returncode, out, err


def _text_of(obj):
    """Extract a string from an rg-style JSON {text|bytes} object."""
    if not isinstance(obj, dict):
        return ""
    if "text" in obj and isinstance(obj["text"], str):
        return obj["text"]
    if "bytes" in obj:
        return "<non-utf8 base64:%s>" % obj["bytes"]
    return ""


def _clip(s):
    s = s.rstrip("\r\n")
    if len(s) > MAX_LINE_CHARS:
        return s[:MAX_LINE_CHARS] + " ...[line truncated]"
    return s


def tool_search(args):
    pattern = _as_str(args, "pattern", required=True)
    path = _as_str(args, "path", ".")
    fixed = _as_bool(args, "fixed_strings")
    icase = _as_bool(args, "ignore_case")
    word = _as_bool(args, "word_regexp")
    ftype = _as_str(args, "file_type")
    glob = _as_str(args, "glob")
    context = _as_int(args, "context", 0, 0, 20)
    max_results = _as_int(args, "max_results", SEARCH_DEFAULT_MAX, 1, SEARCH_CAP)

    argv = [find_fang(), "--json"]
    if fixed:
        argv.append("-F")
    if icase:
        argv.append("-i")
    if word:
        argv.append("-w")
    if ftype:
        argv += ["-t", ftype]
    if glob:
        argv += ["-g", glob]
    if context:
        argv += ["-C", str(context)]
    argv += ["--", pattern, path]

    t0 = time.monotonic()
    rc, out, err = run_fang(argv)
    wall_ms = (time.monotonic() - t0) * 1000.0

    if rc not in (0, 1):
        raise ToolError(err or "fang exited with code %d" % rc)

    events = []  # (kind, file, line_number, text, submatches) in output order
    summary = None
    truncated_output = len(out.encode("utf-8", "replace")) >= MAX_OUTPUT_BYTES

    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        rtype = rec.get("type")
        data = rec.get("data") or {}
        if rtype == "summary":
            summary = data
            continue
        if rtype not in ("match", "context"):
            continue
        subs = []
        for sm in data.get("submatches") or []:
            subs.append({
                "text": _text_of(sm.get("match")),
                "start": sm.get("start"),
                "end": sm.get("end"),
            })
        events.append((
            rtype,
            _text_of(data.get("path")),
            data.get("line_number"),
            _clip(_text_of(data.get("lines"))),
            subs,
        ))

    matches = []
    for i, (kind, f, ln, text, subs) in enumerate(events):
        if kind != "match":
            continue
        m = {"file": f, "line_number": ln, "text": text, "submatches": subs}
        if context and isinstance(ln, int):
            before, after = [], []
            j = i - 1
            while j >= 0 and len(before) < context:
                k2, f2, ln2, t2, _ = events[j]
                if f2 != f or not isinstance(ln2, int) or ln2 != ln - len(before) - 1:
                    break
                before.append({"line_number": ln2, "text": t2})
                j -= 1
            j = i + 1
            while j < len(events) and len(after) < context:
                k2, f2, ln2, t2, _ = events[j]
                if f2 != f or not isinstance(ln2, int) or ln2 != ln + len(after) + 1:
                    break
                after.append({"line_number": ln2, "text": t2})
                j += 1
            before.reverse()
            if before:
                m["before"] = before
            if after:
                m["after"] = after
        matches.append(m)
    total_matches = len(matches)

    truncated = total_matches > max_results or truncated_output
    matches = matches[:max_results]

    elapsed_ms = None
    stats = {}
    if summary:
        et = summary.get("elapsed_total") or {}
        if "secs" in et or "nanos" in et:
            elapsed_ms = round(et.get("secs", 0) * 1000.0 + et.get("nanos", 0) / 1e6, 3)
        st = summary.get("stats") or {}
        stats = {
            "total_matches": st.get("matches"),
            "matched_lines": st.get("matched_lines"),
            "files_searched": st.get("searches"),
            "files_with_match": st.get("searches_with_match"),
        }
    if elapsed_ms is None:
        elapsed_ms = round(wall_ms, 3)

    result = {
        "matches": matches,
        "matches_returned": len(matches),
        "truncated": truncated,
        "elapsed_ms": elapsed_ms,
    }
    result.update({k: v for k, v in stats.items() if v is not None})
    if err and rc == 0:
        result["warnings"] = err
    return result


def tool_files(args):
    path = _as_str(args, "path", ".")
    ftype = _as_str(args, "file_type")
    glob = _as_str(args, "glob")
    hidden = _as_bool(args, "hidden")
    max_results = _as_int(args, "max_results", FILES_DEFAULT_MAX, 1, FILES_CAP)

    argv = [find_fang(), "--files"]
    if ftype:
        argv += ["-t", ftype]
    if glob:
        argv += ["-g", glob]
    if hidden:
        argv.append("--hidden")
    argv += ["--", path]

    t0 = time.monotonic()
    rc, out, err = run_fang(argv)
    elapsed_ms = round((time.monotonic() - t0) * 1000.0, 3)

    if rc == 1:
        files = []
    elif rc != 0:
        raise ToolError(err or "fang exited with code %d" % rc)
    else:
        files = [l for l in out.splitlines() if l]

    total = len(files)
    truncated = total > max_results
    files = files[:max_results]
    result = {
        "files": files,
        "files_returned": len(files),
        "total_files": total,
        "truncated": truncated,
        "elapsed_ms": elapsed_ms,
    }
    if err:
        result["warnings"] = err
    return result


TOOLS = [
    {
        "name": "fang_search",
        "description": (
            "Search file contents with fang (fast ripgrep-compatible search). "
            "Returns structured matches: file, line_number, text, submatches. "
            "Exit code 1 (no matches) returns an empty list, not an error. "
            "Regex is fang/ripgrep syntax; PCRE2 lookaround is not supported."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "description": "Regex pattern (or literal if fixed_strings is true)."},
                "path": {"type": "string", "description": "File or directory to search.", "default": "."},
                "fixed_strings": {"type": "boolean", "description": "Treat pattern as a literal string (-F).", "default": False},
                "ignore_case": {"type": "boolean", "description": "Case-insensitive search (-i).", "default": False},
                "word_regexp": {"type": "boolean", "description": "Match whole words only (-w).", "default": False},
                "file_type": {"type": "string", "description": "Only search this file type (-t), e.g. 'py', 'rust', 'rattle'."},
                "glob": {"type": "string", "description": "Include/exclude glob (-g); prefix '!' to exclude."},
                "context": {"type": "integer", "description": "Lines of context before/after each match (-C), 0-20.", "default": 0, "minimum": 0, "maximum": 20},
                "max_results": {"type": "integer", "description": "Max matches to return (default 100, capped at 500).", "default": 100, "minimum": 1, "maximum": 500},
            },
            "required": ["pattern"],
        },
    },
    {
        "name": "fang_files",
        "description": (
            "List files fang would search (respects .gitignore), optionally filtered "
            "by file type or glob. Like 'fang --files'."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory to list.", "default": "."},
                "file_type": {"type": "string", "description": "Only list this file type (-t)."},
                "glob": {"type": "string", "description": "Include/exclude glob (-g); prefix '!' to exclude."},
                "hidden": {"type": "boolean", "description": "Include hidden files and directories (--hidden).", "default": False},
                "max_results": {"type": "integer", "description": "Max files to return (default 200, capped at 1000).", "default": 200, "minimum": 1, "maximum": 1000},
            },
        },
    },
]

HANDLERS = {"fang_search": tool_search, "fang_files": tool_files}


def _result(id_, result):
    return {"jsonrpc": "2.0", "id": id_, "result": result}


def _error(id_, code, message):
    return {"jsonrpc": "2.0", "id": id_, "error": {"code": code, "message": message}}


def _tool_text(payload, is_error=False):
    text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False, indent=1)
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def handle(msg):
    """Handle one JSON-RPC message. Returns a response dict, or None for notifications."""
    if not isinstance(msg, dict):
        return _error(None, -32600, "invalid request")
    method = msg.get("method")
    id_ = msg.get("id")
    is_notification = "id" not in msg
    params = msg.get("params") or {}

    if method == "initialize":
        requested = params.get("protocolVersion") if isinstance(params, dict) else None
        proto = requested if requested in SUPPORTED_PROTOCOLS else DEFAULT_PROTOCOL
        return _result(id_, {
            "protocolVersion": proto,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        })
    if is_notification:
        return None  # notifications/initialized, notifications/cancelled, etc.
    if method == "ping":
        return _result(id_, {})
    if method == "tools/list":
        return _result(id_, {"tools": TOOLS})
    if method == "tools/call":
        if not isinstance(params, dict):
            return _error(id_, -32602, "params must be an object")
        name = params.get("name")
        args = params.get("arguments") or {}
        handler = HANDLERS.get(name)
        if handler is None:
            return _error(id_, -32602, "unknown tool: %r" % name)
        if not isinstance(args, dict):
            return _result(id_, _tool_text("arguments must be an object", True))
        try:
            return _result(id_, _tool_text(handler(args)))
        except ToolError as e:
            return _result(id_, _tool_text(str(e), True))
        except Exception as e:  # never crash the server on one bad call
            return _result(id_, _tool_text("internal error: %s: %s" % (type(e).__name__, e), True))
    return _error(id_, -32601, "method not found: %r" % method)


def main():
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer
    for raw in stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            msg = json.loads(line.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            resp = _error(None, -32700, "parse error")
            stdout.write((json.dumps(resp) + "\n").encode("utf-8"))
            stdout.flush()
            continue
        if isinstance(msg, list):
            responses = [r for r in (handle(m) for m in msg) if r is not None]
            resp = responses or None
        else:
            resp = handle(msg)
        if resp is not None:
            stdout.write((json.dumps(resp, ensure_ascii=False) + "\n").encode("utf-8"))
            stdout.flush()


if __name__ == "__main__":
    main()
