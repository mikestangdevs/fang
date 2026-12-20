# fang

**fang** (`fg`) is a fast, line-oriented search tool written in [Rattle](https://github.com/anthropics/rattle) for searching files and directories with regex, literals, PCRE2, Unicode, and compressed archives. By default, it respects `.gitignore` rules and skips hidden and binary files.

- **Version:** `0.2.0`
- **Binary:** 1,731,936 bytes (~1.65 MiB), static-pie Linux x86-64 with AVX2 (no libc dependency). `rg 16.0.0` is 5,220,648 bytes (5.22 MB).
- **Formal proofs:** **19/19** core functions proved `#![total]` (terminating and panic-free) in `kernel/`. The source still contains `unsafe` blocks around libc `close` calls, so it is not zero-`unsafe`.

## Benchmarks

![fang 0.2.0 vs ripgrep 16.0.0 on torvalds/linux](bench/results/fang-vs-rg-linux.png)

`hyperfine` warm-cache medians on `torvalds/linux` (97,399 files, 2.1 GB), 3 warmups and 7 runs, `fang 0.2.0` vs `ripgrep 16.0.0` (PCRE2 10.45 JIT). Speedup is `rg / fang`.

| Workload | rg 16.0.0 | fang 0.2.0 | vs rg |
|---|---:|---:|---:|
| `PM_RESUME` | 164.61 ms | 115.92 ms | **1.42x** |
| `-n PM_RESUME` | 161.06 ms | 111.79 ms | **1.44x** |
| `-n -i PM_RESUME` | 175.69 ms | 126.94 ms | **1.38x** |
| `--files` | 49.37 ms | 18.04 ms | **2.74x** |
| `PM_RESUME\|PM_SUSPEND\|PM_HIBERNATE\|PM_RESTORE` | 188.04 ms | 141.75 ms | **1.33x** |
| 16 literals | 186.42 ms | 160.34 ms | **1.16x** |
| 32 literals | 179.55 ms | 183.72 ms | 0.98x |
| 32 literals `-i` | 564.59 ms | 240.20 ms | **2.35x** |
| `\b\w{10,}\b` | 1,139.38 ms | 1,620.06 ms | 0.70x |
| `-P '(?<=EXPORT_SYMBOL\()\w+'` | 3,172.86 ms | 155.21 ms | **20.44x** |
| `-P '(?<=CONFIG_)[A-Z0-9_]+'` | 1,564.66 ms | 154.77 ms | **10.11x** |
| `-P '(\w+)\s*==\s*\1'` | 773.06 ms | 225.05 ms | **3.44x** |

On `-z/--search-zip` (pure Rattle, zero external CLI dependencies), fang beats `rg -z` on `.bz2` (**3.9x**), 100-file `.gz` directories (**2.0x**), mixed archive directories (**1.13x**), and 50 MB `.gz` (**1.1x**), while trailing single-file 50 MB `.zst`/`.xz`/`.br` where `rg` shells out to external C/asm decompressors.

Full tables, the literal sets, raw `hyperfine` output, and earlier baselines: [BENCHMARKS.md](BENCHMARKS.md).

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

fang `v0.2.0` is a static binary for **Linux x86-64 with AVX2**. macOS and ARM64 builds are not available yet.

### Install script

```bash
curl -fsSL https://raw.githubusercontent.com/mikestangdevs/fang/main/install.sh | sh
```

The script checks the OS, CPU (AVX2) and SHA-256 checksum, then installs `fang` to `~/.local/bin` (or `/usr/local/bin` when run as root) and adds an `fg` symlink next to it (`fg -> fang`). Override with `FANG_VERSION`, `FANG_INSTALL_DIR` or `FANG_DOWNLOAD_BASE`.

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
ln -sf fang ~/.local/bin/fg
```

Or unpack the full tarball:

```bash
curl -fsSLO https://github.com/mikestangdevs/fang/releases/download/v0.2.0/fang-v0.2.0-x86_64-unknown-linux-static.tar.gz
curl -fsSLO https://github.com/mikestangdevs/fang/releases/download/v0.2.0/SHA256SUMS.txt
sha256sum -c --ignore-missing SHA256SUMS.txt
tar xzf fang-v0.2.0-x86_64-unknown-linux-static.tar.gz
install -m 0755 fang-v0.2.0-x86_64-unknown-linux-static/fang ~/.local/bin/fang
ln -sf fang ~/.local/bin/fg
```

`fg` is a shell builtin in bash, zsh and fish, so add `alias fg='fang'` to your shell rc (`~/.bashrc`, `~/.zshrc`, or for fish `alias fg='fang'; funcsave fg`) to make `fg` run fang.

### Build from source

Requires the Rattle toolchain (`rattle-run`) on Linux x86-64.

```bash
rattle-run -O3 --build-only -o fang .

# Check the 19 #![total] proofs in kernel/
rattle-run --proved -O3 ./kernel
```

## Quick start

fg accepts the common `rg` flags, so existing `rg` commands usually work unchanged:

```bash
fg needle
fg -F 'literal text'
fg -i café
fg -P '(?<=EXPORT_SYMBOL\()\w+'
fg -z needle logs/
fg -n -e alpha -e beta
fg -C 2 needle
fg --json needle
fg -t ts -g '!*test*' needle
fg --files
```

Ignore precedence, lowest to highest, within each directory:

`.gitignore` -> `.ignore` -> `.rgignore` -> `.fgignore`

`.fgignore` is fang's own ignore file and has the highest precedence. `.rgignore` is still read for drop-in compatibility. `.gitignore` applies only inside a git repo.

## AI coding agents

fang works anywhere an agent would call `rg`, including `--json` output and glob filters such as `fg --files -g '*.py' --sort=modified`. Full docs: [`integrations/README.md`](integrations/README.md).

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
- [BENCHMARKS.md](BENCHMARKS.md): `torvalds/linux`, Unicode, PCRE2, `-z`, and warm/cold baseline benchmarks.

## License

MIT. See [LICENSE](LICENSE).
