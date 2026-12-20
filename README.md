# fang

**fang** (`fng`) recursively searches directories for regex patterns at SIMD speed. Written in [Rattle](https://github.com/anthropics/rattle), it respects `.gitignore` rules and skips hidden and binary files by default.

- **Version:** `0.2.2`
- **Binary:** 1,781,744 bytes (~1.70 MiB), static-pie Linux x86-64 with AVX2 (no libc dependency). `rg 16.0.0` is 5,220,648 bytes (5.22 MB).
- **Formal proofs:** **19/19** core functions proved `#![total]` (terminating and panic-free) in `kernel/`. The source still contains `unsafe` blocks around libc `close` calls, so it is not zero-`unsafe`.

## Benchmarks

![fang v0.2.2 vs ripgrep 16.0.0 on torvalds/linux](bench/results/fang-vs-rg-linux.png)

`hyperfine` warm-cache medians on `torvalds/linux` (97,399 files, 2.1 GB), 3 warmups and 7 runs, `fang` `v0.2.2` vs `ripgrep 16.0.0` (PCRE2 10.45 JIT). Speedup is `rg / fang`. fang is faster on all 12 workloads.

| Workload | rg 16.0.0 | fang v0.2.2 | vs rg |
|---|---:|---:|---:|
| `PM_RESUME` | 158.84 ms | 107.44 ms | **1.48x** |
| `-n PM_RESUME` | 153.10 ms | 102.63 ms | **1.49x** |
| `-n -i PM_RESUME` | 166.44 ms | 112.37 ms | **1.48x** |
| `--files` | 41.37 ms | 17.51 ms | **2.36x** |
| `PM_RESUME\|PM_SUSPEND\|PM_HIBERNATE\|PM_RESTORE` | 177.01 ms | 110.48 ms | **1.60x** |
| 16 literals | 168.70 ms | 115.51 ms | **1.46x** |
| 32 literals | 175.16 ms | 139.27 ms | **1.26x** |
| 32 literals `-i` | 685.90 ms | 209.18 ms | **3.28x** |
| `\b\w{10,}\b` | 1,048.66 ms | 605.17 ms | **1.73x** |
| `-P '(?<=EXPORT_SYMBOL\()\w+'` | 3,164.14 ms | 102.77 ms | **30.79x** |
| `-P '(?<=CONFIG_)[A-Z0-9_]+'` | 1,299.23 ms | 113.13 ms | **11.48x** |
| `-P '(\w+)\s*==\s*\1'` | 679.86 ms | 224.91 ms | **3.02x** |

### Single large file (700 MB)

`hyperfine` warm-cache medians on one 700,007,646-byte text file (19,320,505 lines), same machine and settings as above. fang is faster on all 6 workloads.

| Workload | rg 16.0.0 | fang v0.2.2 | vs rg |
|---|---:|---:|---:|
| `'Sherlock Holmes'` | 191.53 ms | 27.32 ms | **7.01x** |
| `-i 'Sherlock Holmes'` | 257.52 ms | 35.05 ms | **7.35x** |
| 5-literal alternation | 243.74 ms | 29.12 ms | **8.37x** |
| `-n 'Sherlock Holmes'` | 225.61 ms | 29.67 ms | **7.60x** |
| `\b\w{10,}\b` | 2731.23 ms | 237.38 ms | **11.51x** |
| `-P '(?<=Mr\.\s)Holmes'` | 958.43 ms | 28.91 ms | **33.16x** |

Peak memory on the literal searches is ~6 MB for fang vs ~707 MB for rg, because fang splits a large file into chunks searched across threads while rg scans a single file single-threaded.

On `-z/--search-zip` (pure Rattle, zero external CLI dependencies), fang beats `rg -z` on `.bz2` (**3.9x**), 100-file `.gz` directories (**2.0x**), mixed archive directories (**1.13x**), and 50 MB `.gz` (**1.1x**), while trailing single-file 50 MB `.zst`/`.xz`/`.br` where `rg` shells out to external C/asm decompressors.

Full tables, the repeat pass, the literal sets, the `microsoft/vscode` polyglot/UTF-8 suite, raw `hyperfine` output, and earlier baselines: [BENCHMARKS.md](BENCHMARKS.md).

## Features

- Parallel SIMD literal and regex search.
- 256-bit AVX2 Fat Teddy multi-literal search for alternations of many literals.
- PCRE2 engine written in pure Rattle (`-P`/`--pcre2`, `--engine=pcre2|auto`): lookahead, lookbehind, backreferences, atomic groups, possessive quantifiers, and `\K`.
- Full Unicode `\w`, `\b`, `\d`, `\s`, `-i`, and `-S`.
- Compressed-file search (`-z`) in pure Rattle for `.gz`, `.bz2`, `.zst`, `.xz`, `.lzma`, `.br`, `.lz4`, and `.Z`.
- UTF-16 LE/BE BOM auto-transcoding.
- Full-file binary detection.
- Ignore files: `.gitignore`, `.ignore`, `.rgignore`, and `.fgignore`.
- `--json` output and agent-ready file listing (`--files`, globs, `--sort`).

## Install

fang `v0.2.2` is a static binary for **Linux x86-64 with AVX2**. macOS and ARM64 builds are not available yet.

### Install script

```bash
curl -fsSL https://raw.githubusercontent.com/mikestangdevs/fang/main/install.sh | sh
```

The script checks the OS, CPU (AVX2) and SHA-256 checksum, then installs the binary as `fng` in `~/.local/bin` (or `/usr/local/bin` when run as root). Override with `FANG_VERSION`, `FANG_INSTALL_DIR` or `FANG_DOWNLOAD_BASE`.

### Homebrew (Linuxbrew on x86-64)

```bash
brew tap mikestangdevs/fang
brew install fang
```

The tap formula installs the prebuilt Linux x86-64 binary, so it works on Linuxbrew x86-64 with AVX2, not on macOS.

### Direct download

From [GitHub Releases](https://github.com/mikestangdevs/fang/releases/tag/v0.2.2), download the tarball `fang-v0.2.2-x86_64-unknown-linux-static.tar.gz` (binary, man page, completions, LICENSE, README) or the raw static binary `fang-linux-x86_64`, plus `SHA256SUMS.txt`:

```bash
curl -fsSLO https://github.com/mikestangdevs/fang/releases/download/v0.2.2/fang-linux-x86_64
curl -fsSLO https://github.com/mikestangdevs/fang/releases/download/v0.2.2/SHA256SUMS.txt
sha256sum -c --ignore-missing SHA256SUMS.txt
install -m 0755 fang-linux-x86_64 ~/.local/bin/fng
```

Or unpack the full tarball:

```bash
curl -fsSLO https://github.com/mikestangdevs/fang/releases/download/v0.2.2/fang-v0.2.2-x86_64-unknown-linux-static.tar.gz
curl -fsSLO https://github.com/mikestangdevs/fang/releases/download/v0.2.2/SHA256SUMS.txt
sha256sum -c --ignore-missing SHA256SUMS.txt
tar xzf fang-v0.2.2-x86_64-unknown-linux-static.tar.gz
install -m 0755 fang-v0.2.2-x86_64-unknown-linux-static/fang ~/.local/bin/fng
```

### Build from source

Requires the Rattle toolchain (`rattle-run`) on Linux x86-64.

```bash
rattle-run -O3 --build-only -o fng .

# Check the 19 #![total] proofs in kernel/
rattle-run --proved -O3 ./kernel
```

## Quick start

fng accepts the common `rg` flags, so existing `rg` commands usually work unchanged:

```bash
fng needle
fng -F 'literal text'
fng -i café
fng -P '(?<=EXPORT_SYMBOL\()\w+'
fng -z needle logs/
fng -n -e alpha -e beta
fng -C 2 needle
fng --json needle
fng -t ts -g '!*test*' needle
fng --files
```

Ignore precedence, lowest to highest, within each directory:

`.gitignore` -> `.ignore` -> `.rgignore` -> `.fgignore`

`.fgignore` is fang's own ignore file and has the highest precedence. `.rgignore` is still read for drop-in compatibility. `.gitignore` applies only inside a git repo.

## AI coding agents

fang works anywhere an agent would call `rg`, including `--json` output and glob filters such as `fng --files -g '*.py' --sort=modified`. Full docs: [`integrations/README.md`](integrations/README.md).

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

If the `fng` binary is not on `PATH`:

```bash
claude mcp add fang -e FANG_BIN=/path/to/fng -- python3 /path/to/fang/integrations/mcp/fang_mcp.py
```

## Limitations

- Linux x86-64 with AVX2 only (macOS and ARM64 are blocked on Rattle compiler targets).
- Unicode property escapes (`\p{...}`) are not yet implemented.
- PCRE2 recursive subpatterns (`(?R)`), conditional groups, and backtracking verbs are not yet implemented.
- Single-file 50 MB `.zst`/`.xz`/`.br` decompression in pure Rattle is slower than `rg -z` shelling out to native C/asm tools.

## Documentation

- [CHANGELOG.md](CHANGELOG.md): release notes and known limitations.
- [doc/fang.1](doc/fang.1): man page. View it with `man -l doc/fang.1`.
- [completions/](completions/): shell completions for bash (`fang.bash`), zsh (`_fang`) and fish (`fang.fish`).
- [PARITY.md](PARITY.md): feature comparison with ripgrep 16.0.0.
- [BENCHMARKS.md](BENCHMARKS.md): `torvalds/linux`, 700 MB single file, `microsoft/vscode`, Unicode, PCRE2, `-z`, and warm/cold baseline benchmarks.

## License

MIT. See [LICENSE](LICENSE).
