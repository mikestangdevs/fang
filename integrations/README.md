# fang integrations for AI coding agents

fang works anywhere an agent would call `rg`: same flags, same exit codes, and `rg`-compatible `--json` output. This folder adds three ways to point coding agents at it.

| Path | What it is |
|---|---|
| [`claude-code/SKILL.md`](claude-code/SKILL.md) | Claude Code skill: when to use fang, best flags, differences from rg |
| [`claude-code/CLAUDE.md.snippet`](claude-code/CLAUDE.md.snippet) | Short snippet to paste into a project's `CLAUDE.md` |
| [`mcp/fang_mcp.py`](mcp/fang_mcp.py) | Zero-dependency Python 3 MCP server (stdio, JSON-RPC 2.0) |
| [`mcp/test_mcp.py`](mcp/test_mcp.py) | End-to-end smoke test for the MCP server |

All of these need fang installed as the `fng` command (see the main [README](../README.md#install)). fang is Linux x86-64 with AVX2 only.

## Claude Code skill

Install for your user:

```bash
mkdir -p ~/.claude/skills/fang
cp integrations/claude-code/SKILL.md ~/.claude/skills/fang/SKILL.md
```

Or for one project only, copy it to `.claude/skills/fang/SKILL.md` in that project. Claude Code loads the skill when a task involves searching code.

## CLAUDE.md snippet

Append the snippet to your project's `CLAUDE.md` (or `~/.claude/CLAUDE.md` for all projects):

```bash
cat integrations/claude-code/CLAUDE.md.snippet >> CLAUDE.md
```

## MCP server

`mcp/fang_mcp.py` uses only the Python 3 standard library, so there is nothing to `pip install`. It finds fang through the `FANG_BIN` environment variable, or `fng` on `PATH` (falling back to `fang` if an older install put `fang` there).

Register it with Claude Code:

```bash
claude mcp add fang -- python3 /path/to/fang/integrations/mcp/fang_mcp.py
```

If `fng` is not on `PATH`:

```bash
claude mcp add fang -e FANG_BIN=/path/to/fng -- python3 /path/to/fang/integrations/mcp/fang_mcp.py
```

For other MCP clients, use the same command in their server config, for example:

```json
{
  "mcpServers": {
    "fang": {
      "command": "python3",
      "args": ["/path/to/fang/integrations/mcp/fang_mcp.py"],
      "env": { "FANG_BIN": "/path/to/fng" }
    }
  }
}
```

### Tools

**`fang_search`** runs `fang --json` and returns structured matches.

| Parameter | Type | Default | Notes |
|---|---|---|---|
| `pattern` | string | required | Regex, or literal text with `fixed_strings` |
| `path` | string | `"."` | File or directory |
| `fixed_strings` | bool | `false` | `-F` |
| `ignore_case` | bool | `false` | `-i` |
| `word_regexp` | bool | `false` | `-w` |
| `file_type` | string | none | `-t`, e.g. `"py"` |
| `glob` | string | none | `-g`, prefix `!` to exclude |
| `context` | int | `0` | `-C`, 0 to 20; adds `before` / `after` lines to each match |
| `max_results` | int | `100` | Capped at 500 |

Result: `matches` (each with `file`, `line_number`, `text`, `submatches`), plus `matches_returned`, `truncated`, `elapsed_ms`, and fang's totals (`total_matches`, `matched_lines`, `files_searched`, `files_with_match`). Lines longer than 500 characters are clipped.

**`fang_files`** runs `fang --files` and lists the files fang would search (respecting ignore files).

| Parameter | Type | Default | Notes |
|---|---|---|---|
| `path` | string | `"."` | Directory |
| `file_type` | string | none | `-t` |
| `glob` | string | none | `-g` |
| `hidden` | bool | `false` | `--hidden` |
| `max_results` | int | `200` | Capped at 1000 |

Result: `files`, `files_returned`, `total_files`, `truncated`, `elapsed_ms`.

### Behavior

- Arguments are passed as an argv list, never through a shell, and `--` is always placed before the pattern and path, so patterns or paths starting with `-` are safe.
- Exit code 1 (no matches) returns an empty result, not an error.
- Exit code 2 (bad regex, missing path, unknown file type) returns `isError: true` with fang's stderr message.
- Each fang call has a 30 second timeout (`FANG_MCP_TIMEOUT` overrides it).
- Transport is newline-delimited JSON-RPC 2.0 over stdio. `initialize`, `notifications/initialized`, `ping`, `tools/list` and `tools/call` are supported.

## Test

```bash
python3 integrations/mcp/test_mcp.py
```

The test uses `./fang` at the repo root, or `FANG_BIN` if set. It checks the handshake, tool schemas, a real search in `src/`, a no-match search, an invalid regex, a missing path, file listing by type and glob, and the missing-binary error.
