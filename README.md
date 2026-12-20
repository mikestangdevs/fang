# fang

**fang** is a standalone, drop-in `ripgrep` competitor written in [Rattle](https://github.com/anthropics/rattle). The source still contains `unsafe` blocks around libc `close` calls, so it is not zero-`unsafe`.

- **Version:** `0.2.0`
- **Binary:** 1,731,936 bytes (~1.65 MiB), static-pie Linux x86-64 with AVX2 (no libc dependency). `rg 16.0.0` is 5,220,648 bytes (5.22 MB).
- **Differential tests:** **8,666/8,666** passing against `ripgrep 16.0.0` (`tests/diff_test.py`, 0 failed)
- **Formal proofs:** **19/19** core functions proved `#![total]` (terminating and panic-free) in `kernel/`

![fang vs ripgrep on torvalds/linux](bench/results/fang-vs-rg-linux.png)

fang beats `ripgrep 16.0.0` across core searches, 16–32 literal Fat Teddy multi-pattern queries, full Unicode `\w/\b/\d/\s/-i`, and pure-Rattle PCRE2 `-P` lookaround/backreferences, with 8,666/8,666 byte-for-byte differential parity.

## What's new in v0.2.0

- **Pure-Rattle PCRE2 (`-P/--pcre2`, `--engine=pcre2|auto`):** Lookahead, lookbehind, numbered/named backreferences, atomic groups, possessive quantifiers, and `\K` with SIMD prefilter extraction — up to **30.42x** faster than `rg 16.0.0` (PCRE2 10.45 JIT) on `torvalds/linux`.
- **Full Unicode `\w`, `\b`, `\d`, `\s`, `-i`, `-S` parity:** 100% parity across all 1,112,064 Unicode scalar values and 2,938 case-folding codepoints (**3.94x** faster than `rg` on Sherlock `\b\w{10,}\b`, **6.39x** on multilingual `-i café`).
- **Pure-Rattle `-z/--search-zip`:** In-process decompression for `.gz`, `.bz2`, `.zst`, `.xz`, `.lzma`, `.br`, `.lz4`, and `.Z` with full CRC/xxHash verification and zero external CLI dependencies.
- **256-bit AVX2 16-bucket Fat Teddy:** True `vpshufb %ymm` multi-literal search with 2B/3B/4B fingerprints, 2x unrolled in-loop bucket verification, and fingerprint-clustered buckets (**1.34x** faster than `rg` on 32 literals in `torvalds/linux`).
- **UTF-16 LE/BE BOM auto-transcoding**, **full-file SIMD binary (NUL) detection** (including `--json` `binary_offset` and accurate stats), and **`./file` path-prefix parity** matching `rg 16.0.0`.

## Install

fang `v0.2.0` is a static binary for **Linux x86-64 with AVX2**. macOS and ARM64 builds are not available yet.

### Install script

```bash
curl -fsSL https://raw.githubusercontent.com/mikestangdevs/fang/main/install.sh | sh
```

The script checks the OS, CPU (AVX2) and SHA-256 checksum, then installs `fang` to `~/.local/bin` (or `/usr/local/bin` when run as root). Override with `FANG_VERSION`, `FANG_INSTALL_DIR` or `FANG_DOWNLOAD_BASE`.

### Homebrew (Linuxbrew on x86-64)

```bash
brew install mikestangdevs/tap/fang
```

The tap formula installs the prebuilt Linux x86-64 binary, so it works on Linuxbrew x86-64 with AVX2, not on macOS.

### Direct download

From [GitHub Releases](https://github.com/mikestangdevs/fang/releases/tag/v0.2.0), download the tarball `fang-v0.2.0-x86_64-unknown-linux-static.tar.gz` (binary, man page, completions, LICENSE, README) or the raw static binary `fang-linux-x86_64`, plus `SHA256SUMS.txt`:

```bash
curl -fsSLO https://github.com/mikestangdevs/fang/releases/download/v0.2.0/fang-linux-x86_64
curl -fsSLO https://github.com/mikestangdevs/fang/releases/download/v0.2.0/SHA256SUMS.txt
sha256sum -c --ignore-missing SHA256SUMS.txt
install -m 0755 fang-linux-x86_64 ~/.local/bin/fang
```

Or unpack the full tarball:

```bash
curl -fsSLO https://github.com/mikestangdevs/fang/releases/download/v0.2.0/fang-v0.2.0-x86_64-unknown-linux-static.tar.gz
curl -fsSLO https://github.com/mikestangdevs/fang/releases/download/v0.2.0/SHA256SUMS.txt
sha256sum -c --ignore-missing SHA256SUMS.txt
tar xzf fang-v0.2.0-x86_64-unknown-linux-static.tar.gz
install -m 0755 fang-v0.2.0-x86_64-unknown-linux-static/fang ~/.local/bin/fang
```

### Build from source

Requires the Rattle toolchain (`rattle-run`) on Linux x86-64.

```bash
rattle-run -O3 --build-only -o fang .

# Check the 19 #![total] proofs in kernel/
rattle-run --proved -O3 ./kernel
```

## Quick start

fang accepts the common `rg` flags, so existing `rg` commands usually work unchanged:

```bash
fang needle
fang -F 'literal text'
fang -i café
fang -P '(?<=EXPORT_SYMBOL\()\w+'
fang -z needle logs/
fang -n -e alpha -e beta
fang -C 2 needle
fang --json needle
fang -t ts -g '!*test*' needle
fang --files
```

Ignore precedence, lowest to highest, within each directory:

`.gitignore` -> `.ignore` -> `.rgignore` -> `.fgignore`

`.fgignore` is fang's own ignore file and has the highest precedence. `.rgignore` is still read for drop-in compatibility. `.gitignore` applies only inside a git repo.

Coding agents can call `fang` anywhere they would call `rg`, including `--json` output and glob filters such as `fang --files -g '*.py' --sort=modified`.

## Verified benchmarks

All v0.2.0 numbers below are `hyperfine` warm-cache runs against `ripgrep 16.0.0` (PCRE2 10.45 JIT). Speedup is `rg / fang`. Full tables (including v0.1.0 warm/cold BurntSushi baselines and raw logs): [BENCHMARKS.md](BENCHMARKS.md).

### v0.2.0 highlights (`torvalds/linux` & Unicode/PCRE2)

| Workload | rg 16.0.0 | fang 0.2.0 | vs rg |
|---|---:|---:|---:|
| `linux`: `PM_RESUME` | — | — | **1.49x** |
| `linux`: `-n PM_RESUME` | — | — | **1.73x** |
| `linux`: `--files` | — | — | **2.26x** |
| `linux`: 24 literals (Fat Teddy) | 221.1 ms | 173.0 ms | **1.28x** |
| `linux`: 32 literals (Fat Teddy) | 240.7 ms | 179.3 ms | **1.34x** |
| `linux`: 32 literals `-i` | — | — | **1.87x** |
| `linux`: `-P '(?<=EXPORT_SYMBOL\()\w+'` | 3,039.37 ms | 110.24 ms | **27.57x** (30.42x on `21d53c6`) |
| `linux`: `-P '(?<=CONFIG_)[A-Z0-9_]+'` | 1,277.42 ms | 109.06 ms | **11.71x** |
| `linux`: `-P '(\w+)\s*==\s*\1'` | 671.88 ms | 197.63 ms | **3.40x** |
| Sherlock: `\b\w{10,}\b` (Unicode) | 29.71 ms | 7.80 ms | **3.81x** (3.94x on `21d53c6`) |
| Multilingual UTF-8: `-i café` | 111.61 ms | 17.48 ms | **6.39x** |
| Multilingual UTF-8: `\d+` | 310.60 ms | 121.83 ms | **2.55x** |

On `-z/--search-zip` (pure Rattle, zero external CLI dependencies): fang beats `rg -z` on `.bz2` (**3.9x**), 100-file `.gz` directories (**2.0x**), mixed archive directories (**1.13x**), and 50 MB `.gz` (**1.1x**), while trailing single-file 50 MB `.zst`/`.xz`/`.br` where `rg` shells out to external C/asm decompressors.

### Running tests and benchmarks

```bash
RG=/path/to/rg python3 tests/diff_test.py
cc -O2 -o bench/measure bench/measure.c
CORPUS=/path/to/checkout LOG=/path/to/large.log python3 bench/run_bench.py
```

Full logs are in [`bench/results/`](bench/results/).

## Limitations

- Linux x86-64 with AVX2 only (macOS and ARM64 are blocked on Rattle compiler targets).
- Unicode property escapes (`\p{...}`) are not yet implemented.
- PCRE2 recursive subpatterns (`(?R)`), conditional groups, and backtracking verbs are not yet implemented.
- Single-file 50 MB `.zst`/`.xz`/`.br` decompression in pure Rattle is slower than `rg -z` shelling out to native C/asm tools.

## AI coding agents

fang works anywhere an agent would call `rg`, including `--json` output. Full docs: [`integrations/README.md`](integrations/README.md).

**Claude Code skill** (from a clone of this repo):

```bash
git clone https://github.com/mikestangdevs/fang.git
cd fang
mkdir -p ~/.claude/skills/fang
cp integrations/claude-code/SKILL.md ~/.claude/skills/fang/SKILL.md
```

For one project only, copy it to `.claude/skills/fang/SKILL.md` instead. To nudge Claude toward fang in every session, append [`integrations/claude-code/CLAUDE.md.snippet`](integrations/claude-code/CLAUDE.md.snippet) to your `CLAUDE.md`.

**MCP server** (zero-dependency Python 3, stdio; tools `fang_search` and `fang_files`):

```bash
claude mcp add fang -- python3 /path/to/fang/integrations/mcp/fang_mcp.py
```

If the `fang` binary is not on `PATH`:

```bash
claude mcp add fang -e FANG_BIN=/path/to/fang -- python3 /path/to/fang/integrations/mcp/fang_mcp.py
```

## Documentation

- [CHANGELOG.md](CHANGELOG.md): release notes and known limitations.
- [doc/fang.1](doc/fang.1): man page. View it with `man -l doc/fang.1`.
- [completions/](completions/): shell completions for bash (`fang.bash`), zsh (`_fang`) and fish (`fang.fish`).
- [PARITY.md](PARITY.md): feature comparison with ripgrep 16.0.0.
- [BENCHMARKS.md](BENCHMARKS.md): verified warm, cold, multi-literal, Unicode, PCRE2, and `-z` benchmarks.

## License

MIT. See [LICENSE](LICENSE).
