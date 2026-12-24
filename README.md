# fang

Recursively search directories for regex patterns at SIMD speed. Written in [Rattle](https://github.com/anthropics/rattle).

A 2.4 MiB static binary with zero index required — faster than `ripgrep 16.0.0` on all **12/12** `torvalds/linux` workloads (up to **31.25x** on PCRE2), **7x–33x** faster on a 700 MB single file (~6 MB peak RAM vs ~707 MB), and **1.5x–16.4x** faster on `microsoft/vscode`.

![fang v0.2.3 speed and peak ram vs ripgrep 16.0.0 on torvalds/linux, and vs ripgrep 16.0.0 and instantgrep v0.0.7 on golang/go](bench/results/fang-speed-ram-table-v0.2.3.png)

Full tables, raw `hyperfine` logs, and single-file / `vscode` / `-z` results in [BENCHMARKS.md](BENCHMARKS.md).

## Install

Linux x86-64 with AVX2 (macOS and ARM64 are not available yet).

```bash
brew tap mikestangdevs/fang
brew install fang
```

Or with the install script:

```bash
curl -fsSL https://raw.githubusercontent.com/mikestangdevs/fang/main/install.sh | sh
```

Prebuilt binaries and checksums are on [GitHub Releases](https://github.com/mikestangdevs/fang/releases/tag/v0.2.3). To build from source with Rattle: `rattle-run -O3 --build-only -o fng .`

## Usage

Drop-in compatible with common `rg` flags. Respects `.gitignore`, `.ignore`, `.rgignore`, and `.fgignore`, and skips hidden and binary files by default.

```bash
fng "pattern" path/                       # recursive regex search
fng -i "todo|fixme" src/                  # case-insensitive alternation
fng -P '(?<=EXPORT_SYMBOL\()\w+'          # PCRE2 lookaround / backrefs
fng -z "timeout" logs/                    # search .gz, .bz2, .zst, .xz, .br
fng --files -g '*.py'                     # list matching files
fng --json "needle"                       # JSON output for tools & agents
```

## AI coding agents

Claude Code uses its bundled ripgrep for built-in search. To make fang that search:

```bash
mkdir -p ~/.claude/fang-bin
ln -sf "$(command -v fng)" ~/.claude/fang-bin/rg
```

Then start Claude with fang's `rg` first on PATH and the bundled ripgrep turned off:

```bash
export USE_BUILTIN_RIPGREP=0
PATH="$HOME/.claude/fang-bin:$PATH" claude
```

For every session, put the same two settings in `~/.claude/settings.json`. PATH in that file is a literal string, so write the full PATH with `~/.claude/fang-bin` first, and expand the home directory yourself. Example shape:

```json
{
  "env": {
    "USE_BUILTIN_RIPGREP": "0",
    "PATH": "/home/USER/.claude/fang-bin:/usr/local/bin:/usr/bin:/bin"
  }
}
```

This puts fang in front of `rg` only for Claude Code, so a normal shell `rg` stays ripgrep. `claude doctor` shows the `rg` path Claude resolved. Linux x86-64 with AVX2 only.

Includes a Claude Code skill (`integrations/claude-code/SKILL.md`) and a zero-dependency MCP server ([full setup](integrations/README.md)):

```bash
claude mcp add fang -- python3 /path/to/fang/integrations/mcp/fang_mcp.py
```

## How it works

1. **Walk** — Parallel `openat` + `getdents64` directory walker with `.gitignore` pruning and multi-threaded large-file chunking
2. **Scan** — 256-bit AVX2 Fat Teddy multi-literal search and Boyer-Moore strided Unicode scanning
3. **Engine** — Pure-Rattle PCRE2 (`-P`) and compressed-file (`-z`) engines with zero external runtime dependencies
4. **Proofs** — 19 core functions proved `#![total]` (terminating and panic-free) in [`kernel/`](kernel/)

## Docs

[BENCHMARKS.md](BENCHMARKS.md) · [PARITY.md](PARITY.md) · [CHANGELOG.md](CHANGELOG.md) · [man page](doc/fang.1) · [completions](completions/)

## License

MIT
