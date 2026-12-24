---
name: fang
description: Fast codebase search using fang (command `fng`, static Linux x86-64) with ripgrep-compatible CLI and --json output.
---

# fang: fast codebase search

`fang` is a drop-in `rg`-style search tool for fang v0.2.3. The command is `fng`. It accepts the same common `rg` flags, including `-P` and `-z`, Unicode word matching (`\w`, `\b`, `\d`, `\s`, `-w`, `-i`), and `./file` paths when searching `.`. Use it anywhere you would use `rg` or `grep -r`.

Check it is installed first: `fng --version` should report `fang 0.2.3`. If it is missing, fall back to `rg`.

Claude Code's built-in search can be pointed at fang by installing fang as `rg` on the PATH Claude sees and setting `USE_BUILTIN_RIPGREP=0`. See [AI coding agents](https://github.com/mikestangdevs/fang#ai-coding-agents) in the fang README.

## When to call fang

- Find where a symbol, string, or regex appears: `fng -n 'parse_args' src`
- Find which files mention something: `fng -l 'TODO'`
- List the files fang would search (respects .gitignore): `fng --files`
- Narrow to a language or glob: `fng -t py 'def main'`, `fng -g '*.ts' 'useState'`
- Get machine-readable results: `fng --json 'needle'`
- PCRE2 lookaround or backreferences: `fng -P '(?<=fn )\w+'`
- Search compressed files: `fng -z 'timeout' logs/`

## Best flags

| Goal | Command |
|---|---|
| Line numbers | `fng -n PATTERN` |
| Only file names with matches | `fng -l PATTERN` |
| List searchable files | `fng --files [PATH]` |
| Restrict by file type | `fng -t <type> PATTERN` (`fng --type-list` shows types) |
| Restrict by glob | `fng -g '*.rs' PATTERN` (prefix `!` to exclude) |
| JSON stream (rg-compatible NDJSON) | `fng --json PATTERN` |
| Literal string, no regex | `fng -F 'a.b(c)'` |
| Case-insensitive | `fng -i PATTERN` |
| Lines of context | `fng -C 2 PATTERN` |
| Whole word only | `fng -w PATTERN` |
| PCRE2 | `fng -P PATTERN` |
| Search compressed files | `fng -z PATTERN` |
| Search hidden files too | `fng --hidden PATTERN` |
| Sort by path for stable output | `fng --sort path PATTERN` |

Exit codes match `rg`: `0` = match found, `1` = no match (not an error), `2` = error (bad regex, missing path, unknown flag). Message goes to stderr.

Put `--` before a pattern or path that starts with `-`: `fng -- -pattern`.

## Platform

Linux x86-64 with AVX2 only. The binary is static, so it runs on any Linux x86-64 distro with AVX2.
