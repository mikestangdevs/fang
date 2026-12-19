---
name: fang
description: Fast codebase search using fang (static Linux x86-64 ripgrep competitor) with ripgrep-compatible CLI and --json output.
---

# fang: fast codebase search

`fang` is a drop-in `rg`-style search tool. Same flags, same ignore rules, same exit codes. Use it anywhere you would use `rg` or `grep -r`.

Check it is installed first: `fang --version`. If it is missing, fall back to `rg`.

## When to call fang

- Find where a symbol, string, or regex appears: `fang -n 'parse_args' src`
- Find which files mention something: `fang -l 'TODO'`
- List the files fang would search (respects .gitignore): `fang --files`
- Narrow to a language or glob: `fang -t py 'def main'`, `fang -g '*.ts' 'useState'`
- Get machine-readable results: `fang --json 'needle'`

## Best flags

| Goal | Command |
|---|---|
| Line numbers | `fang -n PATTERN` |
| Only file names with matches | `fang -l PATTERN` |
| List searchable files | `fang --files [PATH]` |
| Restrict by file type | `fang -t <type> PATTERN` (`fang --type-list` shows types) |
| Restrict by glob | `fang -g '*.rs' PATTERN` (prefix `!` to exclude) |
| JSON stream (rg-compatible NDJSON) | `fang --json PATTERN` |
| Literal string, no regex | `fang -F 'a.b(c)'` |
| Case-insensitive | `fang -i PATTERN` |
| Lines of context | `fang -C 2 PATTERN` |
| Whole word only | `fang -w PATTERN` |
| Search hidden files too | `fang --hidden PATTERN` |
| Sort by path for stable output | `fang --sort path PATTERN` |

Exit codes match `rg`: `0` = match found, `1` = no match (not an error), `2` = error (bad regex, missing path, unknown flag). Message goes to stderr.

Put `--` before a pattern or path that starts with `-`: `fang -- -pattern`.

## Differences from rg

1. **`-P` and `-z` are not supported.** `-P` (PCRE2 lookaround, backreferences) and `-z` (search compressed files) fail with "unknown option". Rewrite lookaround with plain regex, or use `rg` for those.
2. **`\w`, `\b`, `\d`, `\s` and `-i` are ASCII-focused.** Bytes >= 128 count as word bytes, so `-w` can miss a match next to Unicode punctuation such as `·` or `’`. If you need Unicode word boundaries, use `rg`.
3. **No leading `./` when searching `.`.** `rg` prints `./file`, fang prints `file`. Display only; strip `./` before comparing paths.
4. **Platform:** Linux x86-64 with AVX2 only. The binary is static, so it runs on any Linux x86-64 distro.

Other small differences: binary detection checks the first 8 KiB for NUL bytes, and `.fgignore` is a fang-specific ignore file with highest precedence. Full list: `PARITY.md` in the fang repo.
