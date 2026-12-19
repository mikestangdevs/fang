# Changelog

All notable changes to fang are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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

[0.1.0]: https://github.com/mikestangdevs/fang/releases/tag/v0.1.0
