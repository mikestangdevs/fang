# fang

**fang** is a standalone, drop-in `ripgrep` competitor written in [Rattle](https://github.com/anthropics/rattle). The source still contains `unsafe` blocks around libc `close` calls, so it is not zero-`unsafe`.

- **Version:** `0.1.0`
- **Binary:** 940,704 bytes (~919 KiB), Linux x86-64 with AVX2. `rg 16.0.0` is 5,220,648 bytes.
- **Differential tests:** **193/193** passing against `ripgrep 16.0.0` (`tests/diff_test.py`)
- **Formal proofs:** **19/19** core functions proved `#![total]` (terminating and panic-free) in `kernel/`

![fang vs ripgrep on torvalds/linux](bench/results/fang-vs-rg-linux.png)

fang beats `ripgrep 16.0.0` on the 7-repo gauntlet and on BurntSushi's Linux-tree commands, with the exceptions and parity limits listed below.

## Install

fang `v0.1.0` is a static binary for **Linux x86-64 with AVX2**. macOS and ARM64 builds are not available yet.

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

From [GitHub Releases](https://github.com/mikestangdevs/fang/releases/tag/v0.1.0), download the tarball `fang-v0.1.0-x86_64-unknown-linux-static.tar.gz` (binary, man page, completions, LICENSE, README) or the raw static binary `fang-linux-x86_64`, plus `SHA256SUMS.txt`:

```bash
curl -fsSLO https://github.com/mikestangdevs/fang/releases/download/v0.1.0/fang-linux-x86_64
curl -fsSLO https://github.com/mikestangdevs/fang/releases/download/v0.1.0/SHA256SUMS.txt
sha256sum -c --ignore-missing SHA256SUMS.txt
install -m 0755 fang-linux-x86_64 ~/.local/bin/fang
```

Or the tarball, which also has the man page and shell completions:

```bash
curl -fsSLO https://github.com/mikestangdevs/fang/releases/download/v0.1.0/fang-v0.1.0-x86_64-unknown-linux-static.tar.gz
curl -fsSLO https://github.com/mikestangdevs/fang/releases/download/v0.1.0/SHA256SUMS.txt
sha256sum -c --ignore-missing SHA256SUMS.txt
tar xzf fang-v0.1.0-x86_64-unknown-linux-static.tar.gz
install -m 0755 fang-v0.1.0-x86_64-unknown-linux-static/fang ~/.local/bin/fang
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
fang -i sherlock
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

The chart above and the BurntSushi Linux-tree table below are `hyperfine 2.0.0` warm-cache medians (3 warmups, 7 runs) against `ripgrep 16.0.0`. Speedup is `rg median / fang median`.

Cold cache (`POSIX_FADV_DONTNEED` before every run): fang is faster on **10/10** Linux-tree commands (**1.05x–2.23x**) and **14/14** single-file commands (**1.21x–3.36x**). Full warm and cold tables, raw hyperfine logs and copy-paste commands: [BENCHMARKS.md](BENCHMARKS.md).

The two suites below are earlier 7-run warm medians from fang's own timer, `bench/measure`, not hyperfine.

### 7-repo multi-ecosystem gauntlet

Log: [`bench/results/2026-12-19-multi-repo-gauntlet.txt`](bench/results/2026-12-19-multi-repo-gauntlet.txt)

**63/63 wins.** Median speedup **2.66x** (min 1.11x, max 4.98x). Peak RSS on that suite ranged from 4.3–18.4 MB for `rg` and 0.7–15.1 MB for fang; the per-case RSS ratio ranged from 1.07x to 6.14x lower for fang.

The driver script for that suite was not kept. The saved log notes that the cases were reconstructed from the previously saved labels, and that JSON rows were compared after normalizing `./` prefixes and file order.

### torvalds/linux

Log: [`bench/results/2026-12-19-linux-kernel.txt`](bench/results/2026-12-19-linux-kernel.txt)

**14/14 wins**, speedup **1.21x–3.92x**, all marked 1:1 in that log.

### BurntSushi's published ripgrep benchmarks

Logs: [`bench/results/2026-12-19-hyperfine.txt`](bench/results/2026-12-19-hyperfine.txt) (hyperfine, warm and cold). Earlier run with `bench/measure`: [`bench/results/2026-12-19-burntsushi-bench.txt`](bench/results/2026-12-19-burntsushi-bench.txt).

Commands come from the ripgrep README and `benchsuite/benchsuite`.

Linux tree, shallow `torvalds/linux`, warm cache: **10/10 faster**, **1.30x–2.55x**. Output matches `rg` on all 10 after removing the leading `./` that `rg` prints when the search path is `.` and sorting (both tools print in thread order).

| Command | rg median | fang median | vs rg | parity |
|---|---:|---:|---:|---|
| `rg PM_RESUME .` | 149.46 ms | 88.88 ms | 1.68x | same lines |
| `rg -n PM_RESUME .` | 149.09 ms | 88.47 ms | 1.69x | same lines |
| `rg -n -i PM_RESUME .` | 163.82 ms | 97.22 ms | 1.69x | same lines |
| `rg -n '[A-Z]+_RESUME' .` | 153.16 ms | 91.11 ms | 1.68x | same lines |
| `rg -n -w PM_RESUME .` | 153.20 ms | 89.01 ms | 1.72x | same lines |
| `rg -n -w '[A-Z]+_SUSPEND' .` | 154.49 ms | 91.91 ms | 1.68x | same lines |
| `rg -uuu -tc -n -w '[A-Z]+_SUSPEND' .` | 114.79 ms | 88.54 ms | 1.30x | same lines |
| `rg -n 'ERR_SYS\|PME_TURN_OFF\|LINK_REQ_RST\|CFG_BME_EVT' .` | 165.92 ms | 121.66 ms | 1.36x | same lines |
| `rg -n -i 'ERR_SYS\|PME_TURN_OFF\|LINK_REQ_RST\|CFG_BME_EVT' .` | 191.21 ms | 136.86 ms | 1.40x | same lines |
| `rg --files .` | 40.75 ms | 16.01 ms | 2.55x | same lines |

Single file: 157,306,046 byte corpus built from Project Gutenberg's *Adventures of Sherlock Holmes* plus text from those repositories. This is not the ~13 GB OpenSubtitles file in the ripgrep README. Warm cache, fang was faster on all 14 commands (**3.24x–12.19x**). **11/14** matched `rg` byte-for-byte. The three remaining differences are ASCII vs Unicode word boundaries / `\w`. A leading UTF-8 BOM is stripped the way `rg` strips it, and the corpus line of 357,743 bytes is printed in full.

### Slim Teddy

For 4–64 literal patterns, fang uses an 8-bucket Slim Teddy prefilter written with safe `Simd<u8, 16>::swizzle_dyn`. LLVM lowers that to hardware `vpshufb`: 6 `vpshufb` instructions in `scan_teddy3`, 4 in `scan_teddy2`, SSE 16-byte blocks.

## Reproduce

```bash
python3 tests/diff_test.py
cc -O2 -o bench/measure bench/measure.c
CORPUS=/path/to/checkout LOG=/path/to/large.log python3 bench/run_bench.py
```

Full logs are in [`bench/results/`](bench/results/).

## Limitations

- Linux x86-64 with AVX2 only.
- No PCRE2 (`-P`): no lookaround or backreferences.
- No compressed-file search (`-z`).
- `\w`, `\b`, `\d`, `\s`, and `-i` are ASCII-focused. Bytes >= 128 are treated as word bytes, so `-w` can miss a match next to Unicode punctuation such as `·` or `’`.
- No UTF-16 BOM auto-transcoding. A UTF-8 BOM at the start of a file is stripped, matching `rg`.
- Binary detection checks the first 8 KiB for NUL bytes. `rg` checks every read buffer.
- When the search path is `.`, `rg` prints `./file` and fang prints `file`.
- At 12–16 simultaneous lowercase literals, measured cases were faster than fang's previous multi-literal path but some still lost to `rg`.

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

## License

MIT. See [LICENSE](LICENSE).
