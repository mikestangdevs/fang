# fang integrations for AI coding agents

fang works anywhere an agent would call `rg`: same flags, same exit codes, and `rg`-compatible `--json` output. This folder adds ways to point coding agents at it.

| Path | What it is |
|---|---|
| [`claude-code/SKILL.md`](claude-code/SKILL.md) | Claude Code skill: when to use fang and which flags to pass |
| [`claude-code/CLAUDE.md.snippet`](claude-code/CLAUDE.md.snippet) | Short snippet to paste into a project's `CLAUDE.md` |
| [`mcp/fang_mcp.py`](mcp/fang_mcp.py) | Zero-dependency Python 3 MCP server (stdio, JSON-RPC 2.0) |
| [`mcp/test_mcp.py`](mcp/test_mcp.py) | End-to-end smoke test for the MCP server |

All of these need fang installed as the `fng` command (see the main [README](../README.md#install)). fang is Linux x86-64 with AVX2 only. The checks below used fang 0.2.3.

## Native search

Built-in search in these tools runs a program named `rg`. Install fang as `fng`, then expose that binary under the name `rg` in the place each tool reads. File order can differ from ripgrep, including when `--sort=modified` ties. JSON output is usable by these tools; stats such as `bytes_printed` can differ. The [README](../README.md#ai-coding-agents) has the short copy-paste setup.

### Claude Code 2.1.357

Claude Code bundles ripgrep and uses it for built-in Grep and Glob. Official env var [`USE_BUILTIN_RIPGREP`](https://code.claude.com/docs/en/env-vars): set to `0` to use the `rg` on PATH instead of the copy included with Claude Code. Claude looks for `rg`, so fang has to be available under that name.

Install fang as `rg` in a directory only Claude Code will see:

```bash
mkdir -p ~/.claude/fang-bin
ln -sf "$(command -v fng)" ~/.claude/fang-bin/rg
```

Start Claude with that directory first on PATH and the bundled ripgrep turned off:

```bash
export USE_BUILTIN_RIPGREP=0
PATH="$HOME/.claude/fang-bin:$PATH" claude
```

For every session, put the same two settings in `~/.claude/settings.json`. PATH in that file is a literal string, so write the full PATH with `~/.claude/fang-bin` first, and expand the home directory yourself:

```json
{
  "env": {
    "USE_BUILTIN_RIPGREP": "0",
    "PATH": "/home/USER/.claude/fang-bin:/usr/local/bin:/usr/bin:/bin"
  }
}
```

This puts fang in front of `rg` only for Claude Code, so a normal shell `rg` stays ripgrep. Run `claude doctor` and check that the Search line shows `~/.claude/fang-bin/rg`.

A signed-in session used that `rg` for both Grep and Glob. Grep found the same files as ripgrep. Glob listed the same files; with every sample file sharing one modified time, fang and ripgrep 16.0.0 printed those names in opposite order. The skill and MCP server below are optional extras for Claude Code; they do not replace this PATH setup for built-in search.

### OpenCode 1.19.6

OpenCode resolves `rg` from PATH first when that name is a file, then a cached binary, and otherwise downloads ripgrep. `OPENCODE_RIPGREP_PATH` was not present in this build.

```bash
mkdir -p ~/.local/fang-rg
ln -sf "$(command -v fng)" ~/.local/fang-rg/rg
PATH="$HOME/.local/fang-rg:$PATH" opencode
```

Checked with `opencode debug rg search` and `opencode debug rg files`. That is not a model login. Search returned the same two matches as the default run, in the opposite order. File listing with the PATH `rg` printed `.hidden.txt` and `a.txt`.

### pi 1.11.0

pi (`@earendil-works/pi-coding-agent`) looks for `rg` at `<agent dir>/bin/rg` first. The default agent directory is `~/.pi/agent`. `--agent-dir` and `PI_CODING_AGENT_DIR` can move it. If that file is missing, pi runs `rg --version` on PATH and uses the command name `rg`. If `rg` is missing entirely, pi downloads ripgrep into the agent bin directory.

```bash
mkdir -p ~/.pi/agent/bin
ln -sf "$(command -v fng)" ~/.pi/agent/bin/rg
```

A PATH directory that contains `rg` also worked when the agent bin file was absent. `pi -p` ran grep and bash against a local mock OpenAI-compatible server. No real model or login was used. Grep is off unless it is enabled, for example `--tools read,bash,edit,write,grep`. With fang in the agent bin directory, and with the PATH `rg` plus an empty agent directory, grep and `rg --version` ran fang 0.2.3. Match order flipped between runs for both fang and ripgrep 16.0.0 because the sample files shared a modified time.

### Codex 0.180.0

Codex ships ripgrep next to the install and puts that directory on PATH ahead of system dirs inside `codex sandbox`. A PATH prepend outside that directory does not change search. `codex doctor` still reported bundled search after a PATH prepend.

Replace the bundled `rg` file. Find it with `codex doctor` (the Search command path). On the linux x64 npm install that was checked, the file was:

`@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/codex-path/rg`

```bash
codex doctor
BUNDLED_RG=/path/printed/by/codex/doctor
cp -a "$BUNDLED_RG" "$BUNDLED_RG.ripgrep-backup"
cp "$(command -v fng)" "$BUNDLED_RG"
chmod +x "$BUNDLED_RG"
```

Inside `codex sandbox`, `command -v rg` then returned that bundled path, and `rg --version` printed `fang 0.2.3 (rattle)`. Search found the same two matching lines as the original bundled ripgrep 16.0.0, in the opposite order. `rg --files --hidden` listed the same four files, in a different order.

Codex was not logged in. This was `codex sandbox`, not a signed-in model session. After the swap, `codex doctor` still says bundled search, because it only checks that the file exists. An npm update of Codex replaces the bundled file and undoes the swap. Restore the backup if you want the original ripgrep back.

### Gemini CLI 0.74.1

Gemini CLI resolves ripgrep from bundled candidates first, named `rg-<platform>-<arch>` next to the module or under `vendor/ripgrep`. A bundled file skips the trusted-system-path check. PATH is used only when the real path sits under a trusted prefix such as `/usr/bin`, `/bin`, or `/usr/local/bin`. A home-directory `rg` first on PATH resolved to nothing, and Gemini printed `Ripgrep is not available. Falling back to GrepTool.`

The npm install that was checked had no bundled `rg`. Placing fang in the Linux x64 slot made `grep_search` run it:

```bash
ln -sf "$(command -v fng)" /path/to/@google/gemini-cli/bundle/rg-linux-x64
```

The tested path was `@google/gemini-cli/bundle/rg-linux-x64` inside that package. Headless `gemini -p --skip-trust -y` ran against a local mock Gemini API with a dummy key. No real model was used. Search returned `src/a.txt` line 1. A package update would remove a file placed in the install folder. Writing `/usr/local/bin` was permission denied on the check machine. The system `rg` on that machine was ripgrep 14.1.1.

### Grok CLI 1.0.116

Grok CLI on the checked aarch64 machine runs `vendor/rg-15.0.0-override`, which was ripgrep 15.0.0 for aarch64. A live `grok -p` session called grep and ran that vendor file.

Replacing the vendor file does not stick. After a replacement, Grok opened `vendor/rg-15.0.0-override`, wrote a temp file, renamed that temp file over the vendor path, and then executed the restored ripgrep. The replacement never ran. There is no documented setup that makes this swap work.

fang's release binary is Linux x86-64. The Grok build that was checked was aarch64, and fang did not run on that machine.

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
