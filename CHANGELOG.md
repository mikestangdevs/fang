# Changelog

All notable changes to fang are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.3] - 2026-12-23

### Added

- **Unicode property escapes (`\p{...}`, `\P{...}`, `\pL`, `\PL`):** Default regex engine and PCRE2 engine now accept the property names and match sets of `ripgrep 16.0.0`, including general categories, scripts, script extensions, binary properties, and `Age`. `--no-unicode` still rejects `\p{...}` the way rg does.
- **PCRE2 recursive subpatterns, conditional groups, and backtracking verbs:** `(?R)`, `(?0)`, `(?1)`, `(?&name)`, `(?P>name)`, relative `(?+1)`/`(?-1)`, `(?(DEFINE)...)`, `(?(condition)yes|no)`, and `(*ACCEPT)`, `(*FAIL)`, `(*COMMIT)`, `(*PRUNE)`, `(*SKIP)`, `(*THEN)`, `(*MARK:...)`.
- Differential cases covering these features against `ripgrep 16.0.0`.

### Fixed

- **xz streams that omit Compressed Size:** `xz` can write block headers without a compressed size. fang now finds the LZMA2 end marker and searches those files. A truncated stream still prints matches from the bytes that decode cleanly, then exits 2, matching `rg -z`.

### Verification

- **8,766/8,766** differential tests passing against `ripgrep 16.0.0` (8,685 existing cases plus 81 property and PCRE2 cases).
- **19/19** `#![total]` kernel proofs in `kernel/` (`rattle-run --proved -O3 ./kernel` exits 0).

## [0.2.2] - 2026-12-20

Stdin-detection fix and benchmark release.

### Fixed

- **Stdin detection matches `ripgrep 16.0.0`:** with no path argument and a non-TTY stdin, fang now checks `fstat(0)` and reads stdin only when it is a pipe (FIFO), a regular file, or a socket. Character devices such as `/dev/null` and `/dev/zero` now fall back to searching `.`, as rg does. Before, `fng pattern < /dev/null` read stdin and exited 1. An explicit `-` still reads stdin.

### Added

- 19 new stdin differential tests, bringing the suite to **8,685/8,685** against `ripgrep 16.0.0`.
- Two new benchmark suites in [BENCHMARKS.md](BENCHMARKS.md): a 700 MB single file (19,320,505 lines), where fang is faster on 6/6 workloads (**7.01x** to **33.16x**, pass 2 medians) at ~6 MB peak RSS vs ~707 MB for rg on the literal searches; and `microsoft/vscode` (21,741 files, 33 `.gitignore`s, 3,327 non-ASCII files), where fang is faster on 6/6 workloads (**1.50x** to **16.39x**).
- `README.md` adds the 700 MB single-file table.

### Changed

- Benchmark tables and chart now labeled `fang v0.2.2`.

### Verification

- **8,685/8,685** differential tests passing against `ripgrep 16.0.0`.
- **19/19** `#![total]` kernel proofs in `kernel/` (`rattle-run --proved -O3 ./kernel` exits 0).
- **12/12** MCP server tests passing.

## [0.2.1] - 2026-12-20

Performance and packaging release.

### Changed

- **Single CLI command `fng`:** the install script and the Homebrew formula install the binary as `fng`. The `fg` symlink and alias notes added after `v0.2.0` were dropped.
- **Zero-alloc strided `UniClassRun` and `SlimTeddy4` cost model:** on `torvalds/linux`, fang is now faster than `ripgrep 16.0.0` on all 12 benchmark workloads. The two `v0.2.0` losses flipped to wins: `\b\w{10,}\b` is **1.73x** (1,048.66 ms vs 605.17 ms, was 0.70x) and 32 literals is **1.26x** (175.16 ms vs 139.27 ms, was 0.98x). Three independent generalization workloads also win: independent 32 literals **1.51x**, `\b\w{6,12}\b` **2.01x**, `\d{4,}` **1.85x**. See [BENCHMARKS.md](BENCHMARKS.md).
- Refreshed `torvalds/linux` benchmark tables and chart, now labeled `fang v0.2.1`.

### Verification

- **8,666/8,666** differential tests passing against `ripgrep 16.0.0`.
- **19/19** `#![total]` kernel proofs in `kernel/` (`rattle-run --proved -O3 ./kernel` exits 0).
- **12/12** MCP server tests passing.

## [0.2.0] - 2026-12-20

Major ripgrep parity and performance release. Closes all 7 user-facing parity gaps from v0.1.0 while staying ahead of `ripgrep 16.0.0` across core, multi-literal, Unicode, and PCRE2 workloads.

### Added

- **Pure-Rattle PCRE2 engine (`-P/--pcre2`, `--no-pcre2`, `--engine=default|pcre2|auto`, `--auto-hybrid-regex`, `--no-auto-hybrid-regex`, `--pcre2-unicode`, `--no-pcre2-unicode`, `--pcre2-version`):** Bytecode VM supporting lookahead, lookbehind, numbered and named backreferences, atomic groups, possessive quantifiers, and `\K`, with SIMD prefilter extraction and fast-path routing for non-PCRE2 patterns. Up to **30.42x** faster than `rg 16.0.0` (PCRE2 10.45 JIT) on lookbehind queries on `torvalds/linux`.
- **Full Unicode `\w`, `\b`, `\d`, `\s`, `-i`, and `-S` parity (`--unicode`, `--no-unicode`):** 100% parity with `rg 16.0.0` across all 1,112,064 Unicode scalar values and 2,938 case-folding codepoints, with an ASCII-fast-path `UniClassRun` scanner (**3.94x** faster than `rg` on Sherlock `\b\w{10,}\b`, **6.39x** on multilingual `-i café`, **2.55x** on multilingual `\d+`).
- **Pure-Rattle `-z/--search-zip` (`--no-search-zip`):** In-process decompression for `.gz`, `.bz2`, `.zst`, `.xz`, `.lzma`, `.br`, `.lz4`, and `.Z` with full CRC/xxHash checksum verification (including LZ4 `xxh32` block checksums) and zero external CLI dependencies.
- **16-bucket 256-bit AVX2 Fat Teddy:** True 256-bit `vpshufb %ymm` multi-literal search with 2B/3B/4B fingerprints (`FatTeddy4`), 2x unrolled in-loop bucket verification, and fingerprint-clustered buckets. Flips 16–32 literal `torvalds/linux` queries to **1.04x–1.87x** faster than `rg 16.0.0` (32 literals: **179.3 ms** vs `rg` **240.7 ms**, **1.34x**).
- **UTF-16 LE/BE BOM auto-transcoding:** Automatic detection and transcoding matching `rg 16.0.0` (1,840 differential tests).
- **Full-file SIMD binary (NUL) detection (`--binary`, `--no-binary`, `--no-text`):** Scans every read buffer instead of only the first 8 KiB, matching `rg 16.0.0` across implicit recursive quit, explicit mmap, stdin/`--binary`, `--json` `binary_offset`, and `--stats` (2,952 differential tests).
- **`./file` path-prefix parity:** Explicit `.` search arguments now print `./file` and preserve typed trailing slashes, matching `rg 16.0.0` byte-for-byte (159 differential tests).

### Changed

- Differential test suite expanded from **193/193** to **8,666/8,666** passing tests against `ripgrep 16.0.0` (0 failed), including 79 cross-feature interaction tests.
- Statically linked (`static-pie`) Linux x86-64 binary size is now **1,731,936 bytes** (~1.65 MiB) vs `rg 16.0.0` at 5,220,648 bytes (5.22 MB).
- 19/19 core search functions in `kernel/` remain proved `#![total]` by AnTT.

### Fixed

- `--json` `binary_offset` on quit-mode binary files (previously emitted `null`).
- `--json` and `--stats` double-counting when speculative binary search fell back on a late NUL byte.
- Missing `xxh32` block checksum verification in LZ4 decompression.
- Zero-width boundary edge cases (`\b`, `\B`, `\w*`, `--json`/`-o`) on lines without trailing newlines.

### Known limitations

- Linux x86-64 with AVX2 only. No macOS, ARM or other builds yet.
- Single-file 50 MB `.zst`, `.xz`, and `.br` decompression in pure Rattle trails `rg -z` where `rg` shells out to external C/asm tools (while fang wins `.bz2`, multi-file `.gz` directories, mixed archive directories, and 50 MB `.gz`).

## [0.1.0] - 2026-12-19

Initial public release of fang, a ripgrep-style search tool written in Rattle.

### Added

- Statically linked (`static-pie`) Linux x86-64 binary, 940,704 bytes (~919 KiB), requiring AVX2. No libc dependency.
- 19 core search functions in `kernel/` proved `#![total]` (terminating and panic-free) by AnTT.
- Search engine with safe SIMD Teddy2/Teddy3 multi-literal prefilters, memchr-style literal search, and a Lazy DFA with PikeVM fallback.
- ripgrep-compatible command line: 53 long options shown by `--help`, plus 10 long options accepted but not listed there (`--sortr`, `--max-columns`, `--max-columns-preview`, `--encoding`, `--no-hidden`, `--no-multiline`, `--no-fixed-strings`, `--no-config`, `--no-mmap`, `--no-messages`).
- ripgrep-compatible `--json` NDJSON output (`begin`, `match`, `context`, `end`, `summary` records).
- Ignore handling for `.gitignore`, `.ignore`, `.rgignore`, `.git/info/exclude` and the global git ignore, plus fang's own `.fgignore`.
- 38 built-in file types (`--type-list`), including `rattle` (`*.rt`, `*.antt`).
- 193/193 differential tests against ripgrep 16.0.0 (`tests/diff_test.py`).
- Warm-cache and cold-cache hyperfine benchmarks against ripgrep 16.0.0 (`BENCHMARKS.md`).
- Feature comparison with ripgrep 16.0.0 (`PARITY.md`).
- Man page (`doc/fang.1`) and shell completions for bash, zsh and fish (`completions/`).

### Known limitations

- Linux x86-64 with AVX2 only. No macOS, ARM or other builds.
- No PCRE2 (`-P`): no lookaround or backreferences.
- No compressed-file search (`-z`).
- `\w`, `\b`, `\d`, `\s` and `-i` are ASCII-focused. Bytes >= 128 count as word bytes, so `-w` can differ from ripgrep next to Unicode punctuation.
- No UTF-16 BOM auto-transcoding. `-E/--encoding` accepts only `none`, `auto` and `utf-8`. A leading UTF-8 BOM is stripped, matching ripgrep.
- Binary detection checks the first 8 KiB for NUL bytes; ripgrep checks every read buffer.
- When the search path is `.`, ripgrep prints `./file` and fang prints `file`.

[0.2.3]: https://github.com/mikestangdevs/fang/releases/tag/v0.2.3
[0.2.2]: https://github.com/mikestangdevs/fang/releases/tag/v0.2.2
[0.2.1]: https://github.com/mikestangdevs/fang/releases/tag/v0.2.1
[0.2.0]: https://github.com/mikestangdevs/fang/releases/tag/v0.2.0
[0.1.0]: https://github.com/mikestangdevs/fang/releases/tag/v0.1.0
