# Blood port of fang — results

This directory is an experimental Blood-language port of fang. The Rattle sources in `src/` and the released `v0.2.3` binary/tags were not changed.

## Pins

| Item | Value |
|---|---|
| fang base commit | `d0b1449adb54ac8e6b5bae9cd952cc3277b75d63` (`main`) |
| Blood compiler used | `blood 0.0.22 (#22a8a91f, store vintage #97d9c993)` from the `v0.0.22` linux-x86_64 release archive |
| Blood package/library commit | `8521feddc58e75ca224a7cb505c18e1646bd6d9b` (`anomalyco/blood` `dev` at request time) |
| Released fang compared | `fang 0.2.3 (rattle)`, sha256 `f3467e7adece9614cbcb6757a29fd4fffbbd6804e56e3f4b139a3fa9d593f5d2` |
| ripgrep compared | `ripgrep 16.0.0 (rev 669cb4c755)`, musl static |
| bgrep compared | built from the same Blood package commit, reports `bgrep 0.1.9` |

The compiler binary is the published 0.0.22 toolchain. The regex, walk, xz, lz4, and brotli packages were fetched at git rev `8521fedd…`. A self-hosted rebuild of the compiler from `8521fedd` was not performed.

## What was ported

A new CLI in `blood/` implements fang's command-line shape: pattern flags, ignore files (`.gitignore`, `.ignore`, `.rgignore`, `.fgignore`), hidden-file defaults, globs, `-t`/`-T` including the `rattle` type, `--files`, `--json`, `-P`, `-z`, Unicode matching via Blood's regex engine, and the usual output modes (`-n`, `-c`, `-l`, `-o`, `-v`, context, `--vimgrep`).

This is a fang CLI and search driver, not a rename of `bgrep`. `bgrep` was read as a reference and built separately for the speed table.

### Libraries reused

| Library | Role |
|---|---|
| `pkg/regex` | Default DFA/Pike matcher and PCRE matcher (`-P`) |
| `pkg/walk` | gitignore-style glob parser and ignore-rule matcher (`walk.Glob`, `walk.Ignore`) |
| `std.compress.gzip` / `std.compress.zstd` | in-process `-z` for `.gz` / `.zst` |
| `pkg/xz` | in-process `-z` for `.xz` |
| `pkg/lz4` | in-process `-z` for `.lz4` |
| `pkg/brotli` | in-process `-z` for `.br` |

The linux-x64 binary is dynamically linked against glibc (`libc.so.6`). It does not shell out to compressors or other CLIs. Runtime dependencies are those of a normal Blood Linux executable (glibc + dynamic linker), plus whatever the Blood runtime itself needs. There is no extra compressor process.

`.bz2` and a complete `.Z` / `.lzma` decoder are incomplete (see gaps). A small in-process `.Z` LZW sketch exists but is not claimed correct.

## Platforms built and actually executed

| Target | Built | Executed | Evidence |
|---|---|---|---|
| linux-x64 | yes, `blood/fng` (not committed) | yes, on this VM (Ubuntu 24.04, x86-64, AVX2) | `--version`, searches, full `tests/diff_test.py` |
| linux-arm64 | yes, after installing `lld` | yes, under `qemu-aarch64-static -L /usr/aarch64-linux-gnu` | `blood/results/linux-arm64-qemu.txt` (`--version` and a `-n` search) |
| macOS arm64 | no | no | this VM is linux-x64 |
| Windows x86-64 | no | no | this VM is linux-x64 |

Do not treat macOS or Windows as working. The arm64 result is QEMU user-mode on this x86-64 host, not a native arm64 machine.

## Correctness

`tests/diff_test.py` was run unchanged.

| Comparison | Result | Log |
|---|---|---|
| Blood fang vs ripgrep 16.0.0 | **6572/8766** passed (2194 failed) | `blood/results/diff-vs-rg16.txt` |
| Blood fang vs fang 0.2.3 | **6571/8766** passed (2195 failed) | `blood/results/diff-vs-fang023.txt` |

Released fang 0.2.3 is documented as 8766/8766 against rg 16.0.0. This Blood port is not at that bar.

### Behavioral gaps (not exhaustive)

- `-z`: 499 failing cases. `.gz`/`.zst`/`.xz`/`.lz4`/`.br` use in-process decoders; `.bz2` is unimplemented; `.Z`/`.lzma` are incomplete. The test harness creates fixtures with system compressors; the search binary itself does not exec them.
- UTF-16 BOM transcoding: 229 failing cases. A simple UTF-16 decoder is present; byte offsets and some edge cases do not match rg/fang.
- Binary-file handling: 206 failing cases. Explicit binary files print a `binary file matches` notice, but walked-file, `--json` `binary_offset`, mmap/chunk, and `-a`/`--binary` details still diverge.
- Unicode property / `\w` / `\b` cases: 102 failing unicode cases; linux `\b\w{10,}\b` produced 22,342,473 lines vs rg's 22,345,489.
- `--files` on the linux corpus listed 97,787 paths vs rg/fang/bgrep 98,264.
- Path-prefix (`./`) cases: 34 failures.
- Advanced PCRE (`(*SKIP)`, `(*MARK)`, recursion, conditionals): 34 of 81 property/pcre2-advanced cases failed; Blood's PCRE engine documents some of those verbs as unsupported.
- Parent ignore / worktree / `--sort=modified` / `--sortr` / `--max-columns` / `-L` cycle+broken symlink / `-d 0` / `-m 0 --files-without-match` still diverge.
- `-t` does not yet re-include hidden files the way rg/fang do.
- Search is sequential. `-j` is parsed and ignored.

## Performance

Correctness is incomplete, so speed is reported only on linux workloads where Blood fang, fang 0.2.3, ripgrep 16.0.0, and bgrep produced the same sorted stdout and exit code. `--files` and `\b\w{10,}\b` disagreed and were not used for a speed claim.

- Corpus: shallow clone of `torvalds/linux` at `a79543c10b2022bbe6bc557a4c2f945f3b959e9e`, 98,370 tracked files, 2.2G on disk. Commands run inside that checkout with path `.`.
- Machine: Intel Xeon, 4 vCPUs, 15 GiB, Ubuntu 24.04, kernel 6.12, x86-64.
- Settings: `hyperfine --warmup 3 --runs 7`, warm cache, stdout discarded by hyperfine.
- Medians and multiples were computed with Python from the raw hyperfine JSON (`statistics.median` of the 7 wall-clock samples). Multiples are `other median / Blood fang median` only where noted; the table also shows `rg median / Blood median`.

Raw JSON: `blood/results/hyperfine/*.json`. Text logs: `blood/results/hyperfine/*.txt`. Agreement record: `blood/results/linux-output-agreement.json`. Summary: `blood/results/hyperfine-summary.json`.

| Workload | rg 16.0.0 | fang 0.2.3 | Blood fang | bgrep 0.1.9 | rg / Blood | fang / Blood |
|---|---:|---:|---:|---:|---:|---:|
| `PM_RESUME` | 279.20 ms | 206.21 ms | 7609.22 ms | 212.13 ms | 0.04x | 0.03x |
| `-n PM_RESUME` | 291.54 ms | 209.93 ms | 7611.51 ms | 220.44 ms | 0.04x | 0.03x |
| `-n -i PM_RESUME` | 322.49 ms | 226.87 ms | 7819.10 ms | 254.94 ms | 0.04x | 0.03x |
| `PM_RESUME\|PM_SUSPEND\|PM_HIBERNATE\|PM_RESTORE` | 344.28 ms | 229.48 ms | 11136.33 ms | 213.97 ms | 0.03x | 0.02x |
| `-P '(?<=EXPORT_SYMBOL\()\w+'` | 6058.53 ms | 209.86 ms | 5100.85 ms | 210.09 ms | 1.19x | 0.04x |

On the four literal/alternation workloads Blood fang is slower than rg, fang 0.2.3, and bgrep. On the PCRE lookbehind workload Blood fang's median is 1.19x faster than this VM's rg 16.0.0 (6058.53 / 5100.85), and still slower than fang 0.2.3 and bgrep.

Hyperfine median peak RSS on `PM_RESUME`: rg 10.02 MiB, fang 0.2.3 3.96 MiB, Blood fang 42.60 MiB, bgrep 46.79 MiB. A separate `/usr/bin/time -f rss_kb=%M` run is in `blood/results/rss-pm-resume.txt` (rg 9684 KiB, fang 4052 KiB, Blood fang 43700 KiB, bgrep 41340 KiB).

## Binary size

| Binary | Bytes |
|---|---:|
| Blood fang linux-x64 | 1,891,728 |
| Blood fang linux-arm64 | 1,663,608 |
| fang 0.2.3 linux-x86_64 | 2,553,312 |
| ripgrep 16.0.0 musl | 5,220,648 |
| bgrep (this Blood commit) | 4,197,776 |

linux-x64 sha256 `49d65f1a2f271ff6a6bf890321eb19a189af0d82e76ec769508de92261416d18`. linux-arm64 sha256 `f15eccefb58e3829d71513d2785748164696db80c7bdc4c6d94b7939e8ab4edb`.

## Is the Blood build faster or better?

On the measured agreeing linux workloads, Blood fang is **not faster** than fang 0.2.3 or bgrep. It is slower than rg on the literal workloads and modestly faster than rg on one PCRE lookbehind workload.

Measured ways it is better than released fang 0.2.3:

- It produced a linux-arm64 binary that ran under QEMU. Released fang is linux x86-64 AVX2 only.
- The linux-x64 Blood binary is smaller than fang 0.2.3, rg 16.0.0, and bgrep.

It is not better on correctness (6572/8766 vs rg), peak RSS, or literal search speed. Peak RSS is higher than both rg and fang 0.2.3 on the measured workload.
