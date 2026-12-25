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

The first port searched every line with `regex.pike_find_all_bytes`, walked and searched on one thread, and ignored `-j`. That is why literal `PM_RESUME` took about 7.6 s while bgrep took about 0.21 s on the same corpus.

This revision:

- uses `std.bytes.find` for a single case-sensitive `-F` literal
- uses `regex.find_all_bytes` (DFA) per line for ordinary regex, and Pike only when `-r` needs captures
- searches files with `std.tasks.PoolTasks` workers (`-j`, default CPU count)
- keeps hidden files when an ignore whitelist re-includes them, which is why linux `--files` now matches rg

No benchmark input is special-cased.

## Libraries reused

| Library | Role |
|---|---|
| `pkg/regex` | Default matcher and PCRE matcher (`-P`) |
| `pkg/walk` | Glob parser and ignore-rule matcher |
| `std.bytes.find` | Literal scan |
| `std.tasks.PoolTasks` | Parallel file search |
| `std.compress.gzip` / `std.compress.zstd` | in-process `-z` for `.gz` / `.zst` |
| `pkg/xz` | in-process `-z` for `.xz` |
| `pkg/lz4` | in-process `-z` for `.lz4` |
| `pkg/brotli` | in-process `-z` for `.br` |

The linux binaries are dynamically linked against glibc. They do not shell out to compressors. Blood has no bzip2 package, so `.bz2` is not decoded in process.

## Platforms built and actually executed

Build log: `blood/results/platform-builds.txt`.

| Target | Built | Executed | Evidence |
|---|---|---|---|
| linux-x64 | yes | yes, on this VM | `blood/results/linux-x64-run.txt` |
| linux-arm64 | yes | yes, under `qemu-aarch64-static -L /usr/aarch64-linux-gnu` | `blood/results/linux-arm64-qemu.txt` |
| macos-arm64 | no | no | `blood build --target macos-arm64` failed at link on this Linux host |
| macos-x64 | no | no | `blood build --target macos-x64` failed (unsupported relocation) |
| windows-x64 | no | no | build rejected: `fstat` is not available on `x86_64-pc-windows-msvc` |
| windows-arm64 | no | no | build rejected: `fstat` is not available on `aarch64-pc-windows-msvc` |

macOS and Windows were not executed. The arm64 result is QEMU user-mode, not a native arm64 machine. The Blood port does not operate on all machines the toolchain advertises.

## Correctness

`tests/diff_test.py` was run unchanged.

| Comparison | Result | Log |
|---|---|---|
| Blood fang vs ripgrep 16.0.0 | **6949/8766** passed (1817 failed) | `blood/results/diff-vs-rg16.txt` |
| Blood fang vs fang 0.2.3 | **6948/8766** passed (1818 failed) | `blood/results/diff-vs-fang023.txt` |

Previous revision: 6572/8766 vs rg and 6571/8766 vs fang 0.2.3.

### Remaining gaps

Port gaps still open:

- `-z`: 247 failing cases. `.gz`/`.zst`/`.xz`/`.lz4`/`.br` decode in process when the library accepts the stream. Corrupt-stream exit codes still differ. `.bz2` has no Blood decoder. `.lzma` and `.Z` are incomplete.
- UTF-16: 222 failing cases. Decoding is present; `-o -b` offsets and some `--json` / encoding-none cases still differ from rg.
- Binary files: 206 failing cases. Explicit binary matches print a notice, but walked-file, mmap/chunk, and `--json` `binary_offset` details still diverge.
- Unicode: 59 failing cases remain after the `-o` bounds-check fix.
- Parent ignore / worktree: 8 failing cases. Nested-repo isolation is incomplete for some cwd searches.
- `--sort=modified` / `--sortr`, `--max-columns`, `-L` cycles, and `-d 0` still diverge.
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
| `PM_RESUME` | 325.63 ms | 243.33 ms | 1354.91 ms | 231.62 ms | 0.24x | 0.18x |
| `-n PM_RESUME` | 301.81 ms | 214.84 ms | 1342.66 ms | 224.64 ms | 0.22x | 0.16x |
| `-n -i PM_RESUME` | 332.72 ms | 232.24 ms | 1588.05 ms | 241.01 ms | 0.21x | 0.15x |
| `--files` | 98.32 ms | 35.20 ms | 206.57 ms | 31.35 ms | 0.48x | 0.17x |
| `PM_RESUME\|PM_SUSPEND\|PM_HIBERNATE\|PM_RESTORE` | 336.70 ms | 225.90 ms | 1429.41 ms | 218.95 ms | 0.24x | 0.16x |
| `\b\w{10,}\b` | 2057.13 ms | 976.59 ms | 38963.67 ms | 1366.06 ms | 0.05x | 0.03x |
| `-P '(?<=EXPORT_SYMBOL\()\w+'` | 6040.86 ms | 223.90 ms | 1796.76 ms | 210.40 ms | 3.36x | 0.12x |

Literal `PM_RESUME` fell from about 7609 ms to 1354.91 ms. Blood fang is still slower than rg, fang 0.2.3, and bgrep on every workload except the PCRE lookbehind, where it is 3.36x faster than this VM's rg and still slower than fang 0.2.3 and bgrep.

Hyperfine median peak RSS on `PM_RESUME`: rg 10.04 MiB, fang 0.2.3 3.91 MiB, Blood fang 197.18 MiB, bgrep 42.13 MiB. A separate `/usr/bin/time` run is in `blood/results/rss-pm-resume.txt`: rg 10352 KiB, fang 0.2.3 4132 KiB, Blood fang 202064 KiB, bgrep 42472 KiB. On `\b\w{10,}\b`, Blood fang's hyperfine median RSS was 9653.80 MiB because the port keeps every matching line.

## Binary size

| Binary | Bytes |
|---|---:|
| Blood fang linux-x64 | 2,123,200 |
| Blood fang linux-arm64 | 1,947,576 |
| fang 0.2.3 linux-x86_64 | 2,553,312 |
| ripgrep 16.0.0 musl | 5,220,648 |
| bgrep (this Blood commit) | 4,197,776 |

linux-x64 sha256 `90fad502eb03dcab8b2a3353f50cb33c4b10ef6ba64284663b90e66d972f55c4`. linux-arm64 sha256 `73940f24e117d0c60f350dfc9f0665086fd36aa9872d3cec752e87879e7a110f`.

## Is the Blood build faster or better?

On the measured agreeing linux workloads, Blood fang is **not faster** than fang 0.2.3 or bgrep. It is faster than this VM's rg on one PCRE lookbehind workload, and slower than rg on the other six.

Measured ways it is better than released fang 0.2.3:

- A linux-arm64 binary ran under QEMU. Released fang is linux x86-64 AVX2 only.
- The linux-x64 Blood binary is smaller than fang 0.2.3, rg 16.0.0, and bgrep.

It is not better on correctness (6949/8766 vs rg), peak RSS, or literal search speed. It does not run on macOS or Windows from this toolchain host.
