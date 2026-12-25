# Blood port of fang — results

This directory is an experimental Blood-language port of fang. The Rattle sources in `src/` and the released `v0.2.3` binary/tags were not changed.

## Pins

| Item | Value |
|---|---|
| fang base commit | `d0b1449adb54ac8e6b5bae9cd952cc3277b75d63` (`main`) |
| Blood compiler used | `blood 0.0.22 (#22a8a91f, store vintage #97d9c993)` from the `v0.0.22` linux-x86_64 release archive |
| Blood package/library commit | `8521feddc58e75ca224a7cb505c18e1646bd6d9b` |
| Released fang compared | `fang 0.2.3 (rattle)`, sha256 `f3467e7adece9614cbcb6757a29fd4fffbbd6804e56e3f4b139a3fa9d593f5d2` |
| ripgrep compared | `ripgrep 16.0.0 (rev 669cb4c755)`, musl static |
| bgrep compared | built from the same Blood package commit, reports `bgrep 0.1.9` |

## What changed in this revision

The previous revision searched files in parallel, then kept every matching line until the whole tree had been searched. On `\b\w{10,}\b` that retained about 22 million lines and drove hyperfine median RSS to 9653.80 MiB.

This revision:

- searches and prints in batches, then drops each batch, so matching lines are not retained for the whole corpus
- stores hit offsets and slices the current file buffer at print time
- scans a plain literal, including an unflagged pattern such as `PM_RESUME`, across the whole file with `std.bytes.find`
- scans ordinary regexes across the whole file with `regex.find_all_bytes`, then assigns spans to lines
- finds NUL bytes and line breaks with `std.bytes.find`
- decides implicit stdin from portable `std.sys.stdin_stat()` metadata
- accepts `--encoding=none`, `-E`, binary notices, and UTF-16 decoded `-b` offsets closer to ripgrep

No benchmark input is special-cased.

## Libraries reused

| Library | Role |
|---|---|
| `pkg/regex` | Default matcher and PCRE matcher (`-P`) |
| `pkg/walk` | Glob parser and ignore-rule matcher |
| `std.bytes.find` | Literal scan, NUL scan, line split |
| `std.tasks.PoolTasks` | Parallel file search |
| `std.compress.gzip` / `std.compress.zstd` | in-process `-z` for `.gz` / `.zst` |
| `pkg/xz` | in-process `-z` for `.xz` |
| `pkg/lz4` | in-process `-z` for `.lz4` |
| `pkg/brotli` | in-process `-z` for `.br` |

The linux binaries are dynamically linked against glibc. They do not shell out to compressors. Blood has no bzip2 package, so `.bz2` is not decoded in process.

## Platforms built and actually executed

Build and run logs: `blood/results/platform-builds.txt`, `blood/results/platform-runs.txt`.

| Target | Built | Executed | Evidence |
|---|---|---|---|
| linux-x64 | yes | yes, on this VM | `blood/results/linux-x64-run.txt`, `blood/results/platform-runs.txt` |
| linux-arm64 | yes | yes, under `qemu-aarch64-static -L /usr/aarch64-linux-gnu` | `blood/results/linux-arm64-qemu.txt` |
| windows-x64 | yes | yes, under Wine 9.0 on this Linux VM | `blood/results/platform-runs.txt` |
| windows-arm64 | yes | no | PE32+ Aarch64 binary produced; this VM cannot run it |
| macos-arm64 | yes | no | Mach-O arm64 binary produced; this VM has no Darwin runtime |
| macos-x64 | no | no | compile failed: unsupported relocation with subtraction expression |

The earlier Windows failure was this port calling Linux `fstat`. Stdin detection now uses `std.sys.stdin_stat()`. Windows linking needed the MSVC CRT and Windows SDK import libraries; those were supplied with `xwin`. macOS linking needed `ld64.lld` and a macOS 15 SDK.

linux-arm64 is dynamically linked. It needs the interpreter `/lib/ld-linux-aarch64.so.1` and `libc.so.6`. linux-x64 needs `/lib64/ld-linux-x86-64.so.2` and `libc.so.6`.

Committed binaries, all under GitHub's 100 MB file limit:

| Path | Bytes |
|---|---:|
| `blood/dist/fng-linux-x64` | 2,131,584 |
| `blood/dist/fng-linux-arm64` | 1,989,560 |
| `blood/dist/fng-macos-arm64` | 1,989,260 |
| `blood/dist/fng-windows-x64.exe` | 2,214,912 |
| `blood/dist/fng-windows-arm64.exe` | 2,002,944 |

The arm64 linux binary can be run later on a native arm64 machine. macOS-arm64 and windows-arm64 were built and not executed here.

## Correctness

`tests/diff_test.py` was run unchanged.

| Comparison | Result | Log |
|---|---|---|
| Blood fang vs ripgrep 16.0.0 | **7095/8766** passed (1671 failed) | `blood/results/diff-vs-rg16.txt` |
| Blood fang vs fang 0.2.3 | **7094/8766** passed (1672 failed) | `blood/results/diff-vs-fang023.txt` |

Previous revision: 6949/8766 vs rg and 6948/8766 vs fang 0.2.3.

### Remaining gaps

Port gaps still open:

- `-z`: corrupt-stream cases still differ. Blood gzip/zstd/xz/lz4/brotli decompressors fail closed and do not return the partial decoded prefix that `rg -z` searches. `.bz2` has no Blood decoder. `.lzma` and `.Z` remain incomplete.
- UTF-16: some `--json` cases still differ, including a missing trailing newline in the JSON line text for a few odd/EOF files. Decoded `-b` offsets for ordinary UTF-16 now match rg on the checked fixtures.
- Binary files: many quit/convert details still diverge, especially walked-directory `--binary`, late-NUL mmap boundaries, and some `--json` `binary_offset` records.
- Unicode: remaining cases after the earlier `-o` bounds-check fix.
- Parent ignore / worktree, `--sort=modified` / `--sortr`, `--max-columns`, `-L` cycles, and `-d 0` still diverge.
- Advanced PCRE verbs (`(*SKIP)`, `(*MARK)`, recursion): Blood's PCRE engine documents several of these as unsupported. Those failures are library limitations, for example `FAIL [prop -P -o a(*SKIP)b|ad p.txt]` exits 2.

## Performance

All seven linux workloads below produced the same sorted stdout and exit code for Blood fang, fang 0.2.3, ripgrep 16.0.0, and bgrep. Agreement record: `blood/results/linux-output-agreement.json`.

- Corpus: `torvalds/linux` at `a79543c10b2022bbe6bc557a4c2f945f3b959e9e`, 98,370 tracked files, 2.2G.
- Machine: Intel Xeon, 4 vCPUs, 15 GiB, Ubuntu 24.04, kernel 6.12, x86-64.
- Settings: `hyperfine --warmup 3 --runs 7`, warm cache.
- Medians and multiples: Python `statistics.median` of the 7 wall-clock samples in the raw JSON. Multiples are `rg median / Blood fang median` and `fang 0.2.3 median / Blood fang median`, rounded to 2 decimals.

Raw JSON: `blood/results/hyperfine/01-literal.json`, `02-literal-n.json`, `03-literal-n-i.json`, `04-files.json`, `05-alt.json`, `06-pcre.json`, `07-unicode-word.json`. Text logs sit beside them. Summary: `blood/results/hyperfine-summary.json`.

| Workload | rg 16.0.0 | fang 0.2.3 | Blood fang | bgrep 0.1.9 | rg / Blood | fang / Blood |
|---|---:|---:|---:|---:|---:|---:|
| `PM_RESUME` | 292.00 ms | 210.06 ms | 1298.54 ms | 224.27 ms | 0.22x | 0.16x |
| `-n PM_RESUME` | 302.72 ms | 212.06 ms | 1296.62 ms | 222.70 ms | 0.23x | 0.16x |
| `-n -i PM_RESUME` | 331.17 ms | 248.24 ms | 1310.24 ms | 236.04 ms | 0.25x | 0.19x |
| `--files` | 92.62 ms | 32.79 ms | 196.09 ms | 31.13 ms | 0.47x | 0.17x |
| `PM_RESUME\|PM_SUSPEND\|PM_HIBERNATE\|PM_RESTORE` | 343.57 ms | 229.67 ms | 1317.91 ms | 223.72 ms | 0.26x | 0.17x |
| `\b\w{10,}\b` | 2054.97 ms | 990.74 ms | 4300.00 ms | 1358.46 ms | 0.48x | 0.23x |
| `-P '(?<=EXPORT_SYMBOL\()\w+'` | 6095.52 ms | 214.76 ms | 2113.26 ms | 225.40 ms | 2.88x | 0.10x |

Literal `PM_RESUME` is 1298.54 ms, down from 1354.91 ms. Unicode word search is 4300.00 ms, down from 38963.67 ms. Blood fang is still slower than rg, fang 0.2.3, and bgrep on every workload except the PCRE lookbehind, where it is 2.88x faster than this VM's rg and still slower than fang 0.2.3 and bgrep.

Hyperfine median peak RSS on `PM_RESUME`: rg 9.82 MiB, fang 0.2.3 4.04 MiB, Blood fang 102.08 MiB, bgrep 39.55 MiB. A separate `/usr/bin/time` run is in `blood/results/rss-pm-resume.txt`: rg 9800 KiB, fang 0.2.3 4260 KiB, Blood fang 109080 KiB, bgrep 46412 KiB. On `\b\w{10,}\b`, Blood fang's hyperfine median RSS is 613.04 MiB, down from 9653.80 MiB. bgrep on that workload is 240.27 MiB.

The remaining literal gap is general: the walker is slower than bgrep (`--files` 196.09 ms vs 31.13 ms), each file is read and scanned in this port's own loop, and peak RSS stays higher than bgrep. The Unicode print path no longer keeps the whole corpus of matching lines.

## Binary size

| Binary | Bytes |
|---|---:|
| Blood fang linux-x64 | 2,131,584 |
| Blood fang linux-arm64 | 1,989,560 |
| fang 0.2.3 linux-x86_64 | 2,553,312 |
| ripgrep 16.0.0 musl | 5,220,648 |
| bgrep (this Blood commit) | 4,197,776 |

linux-x64 sha256 `4c832364513341131efcc83f39cd7e610a24d25f511e98f24c96587a03e294ac`. linux-arm64 sha256 `0031c9a4522353428306c0fcaacf4c292be8983cf316e099bdf7d76965472dc4`.

## Is the Blood build faster or better?

On the measured agreeing linux workloads, Blood fang is **not faster** than fang 0.2.3 or bgrep. It is faster than this VM's rg on one PCRE lookbehind workload, and slower than rg on the other six.

Measured ways it is better than released fang 0.2.3:

- linux-arm64 ran under QEMU. windows-x64 ran under Wine. macos-arm64 and windows-arm64 binaries were produced. Released fang is linux x86-64 AVX2 only.
- The linux-x64 Blood binary is smaller than fang 0.2.3, rg 16.0.0, and bgrep.

It is not better on correctness (7095/8766 vs rg), peak RSS, or literal search speed. Native macOS and native Windows machines were not available here.
