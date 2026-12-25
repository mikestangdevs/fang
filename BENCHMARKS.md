# Benchmarks

fang 0.2.3 vs ripgrep 16.0.0 (PCRE2 10.45 JIT), measured with [hyperfine](https://github.com/sharkdp/hyperfine) 2.0.0.

![fang v0.2.3 speed and peak ram side by side vs ripgrep 16.0.0 and bgrep 0.1.9 on torvalds/linux, and vs ripgrep 16.0.0 and instantgrep v0.0.7 on golang/go](bench/results/fang-speed-ram-table-v0.2.3.png)

Speed and peak ram picture script: [`bench/side_by_side_dec25.py`](bench/side_by_side_dec25.py). The previous table script is kept at [`bench/table_v0.2.3.py`](bench/table_v0.2.3.py). The speed-only linux chart is kept at [`bench/results/fang-vs-rg-linux.png`](bench/results/fang-vs-rg-linux.png). Median times and peak ram from the bgrep logs: [`bench/summarize_bgrep.py`](bench/summarize_bgrep.py).

## fang v0.2.3 on torvalds/linux, with bgrep 0.1.9 (2026-12-25)

This is the run shown in the linux half of the picture above. The 2026-12-23 table below is the earlier fang vs ripgrep run, and its times are not the same run.

- **fang binary:** sha256 `f3467e7adece9614cbcb6757a29fd4fffbbd6804e56e3f4b139a3fa9d593f5d2`. It reports `fang 0.2.3 (rattle)`. 2,553,312 bytes.
- **ripgrep 16.0.0 binary:** rev `669cb4c755`, 5,220,648 bytes.
- **bgrep 0.1.9 binary:** sha256 `6136bd55dc6ff473388241ff0c4adbd2a6dc852f89e6a38fc9e0ce95c330359c`, 4,451,248 bytes. Default invocation, cache off (`--cache` is opt-in).
- **Corpus:** torvalds/linux at `a7074f67f842e58e67310f62c9c6cf7f575798ec`, 97,399 tracked files, 2.1 GB. Each command runs inside the checkout with path `.`.
- **Machine:** Intel Xeon, 8 vCPUs, 15 GiB, Debian 13.
- **Settings:** `hyperfine --warmup 3 --runs 7`, warm cache. Medians of the 7 per-run wall-clock times and of `memory_peak_resident` (MiB = bytes / 1,048,576).
- **Raw output:** [`bench/results/linux-dec25/`](bench/results/linux-dec25/). Output agreement: [`bench/results/linux-dec25/output-agreement.json`](bench/results/linux-dec25/output-agreement.json).

| Workload | fang v0.2.3 | ripgrep 16.0.0 | bgrep 0.1.9 | fang peak ram | ripgrep peak ram | bgrep peak ram |
|---|---:|---:|---:|---:|---:|---:|
| `PM_RESUME` | 119.30 ms | 208.94 ms | 196.45 ms | 5.04 MiB | 13.32 MiB | 16.66 MiB |
| `-n PM_RESUME` | 145.99 ms | 244.32 ms | 211.93 ms | 4.79 MiB | 13.32 MiB | 16.58 MiB |
| `-n -i PM_RESUME` | 171.66 ms | 261.17 ms | 216.82 ms | 5.29 MiB | 13.44 MiB | 16.93 MiB |
| `--files` | 28.74 ms | 74.44 ms | 32.65 ms | 5.41 MiB | 12.82 MiB | 11.19 MiB |
| `PM_RESUME\|PM_SUSPEND\|PM_HIBERNATE\|PM_RESTORE` | 137.60 ms | 236.00 ms | 201.23 ms | 5.16 MiB | 13.19 MiB | 16.63 MiB |
| 16 literals | 138.63 ms | 235.30 ms | 230.92 ms | 7.29 MiB | 13.57 MiB | 17.26 MiB |
| 32 literals | 150.01 ms | 233.72 ms | 228.90 ms | 7.41 MiB | 13.94 MiB | 17.34 MiB |
| 32 literals `-i` | 189.54 ms | 569.63 ms | 251.66 ms | 9.29 MiB | 14.19 MiB | 17.12 MiB |
| `\b\w{10,}\b` | 639.20 ms | 1,090.15 ms | 984.82 ms | 278.67 MiB | 274.95 MiB | 226.61 MiB |
| `-P '(?<=EXPORT_SYMBOL\()\w+'` | 129.81 ms | 3,078.00 ms | 181.88 ms | 6.29 MiB | 13.43 MiB | 17.20 MiB |
| `-P '(?<=CONFIG_)[A-Z0-9_]+'` | 133.66 ms | 1,314.92 ms | 195.37 ms | 7.66 MiB | 14.94 MiB | 18.61 MiB |
| `-P '(\w+)\s*==\s*\1'` | 269.71 ms | 737.90 ms | 218.13 ms | 6.04 MiB | 13.57 MiB | 17.31 MiB |

On this run, fang is faster than bgrep on 11 of 12 workloads. bgrep is faster on `-P '(\w+)\s*==\s*\1'` (218.13 ms vs 269.71 ms). fang uses less peak ram than bgrep on 11 of 12. bgrep uses less peak ram on `\b\w{10,}\b` (226.61 MiB vs 278.67 MiB). Every measured run exited 0. A later output check found the same sorted matching lines for fang, ripgrep, and bgrep on all 12 workloads.

Later repeat sessions of the close rows are in [`bench/results/bgrep-recheck/`](bench/results/bgrep-recheck/). Those repeats are not the picture. On 32 literals `-i`, fang was faster than bgrep in reruns 1 and 3 (183.64 ms vs 274.83 ms, and 192.22 ms vs 239.95 ms), and bgrep was faster in rerun 2 (215.05 ms vs 250.05 ms). On the `-P` backref, bgrep was faster in reruns 1 and 3 (220.81 ms vs 239.83 ms, and 213.96 ms vs 299.82 ms), and fang was faster in rerun 2 (214.00 ms vs 259.61 ms). On `\b\w{10,}\b`, bgrep stayed lower ram in all three reruns: 227.28, 233.04, and 226.23 MiB, vs fang 279.70, 281.67, and 275.46 MiB.

## fang v0.2.3 on torvalds/linux (2026-12-23)

- **fang binary:** sha256 `f3467e7adece9614cbcb6757a29fd4fffbbd6804e56e3f4b139a3fa9d593f5d2`, built from main `43ea8a259dc6e4d42f2c92b5e429c2a030ae9fe0`. It reports `fang 0.2.3 (rattle)`.
- **ripgrep 16.0.0 binary:** `5,220,648 bytes` (5.22 MB), static-pie Linux x86-64.
- **Corpus:** shallow clone of torvalds/linux at `a7074f67f842`, 97,399 tracked files, 2.1 GB on disk. Each command runs inside the checkout with path `.`.
- **Machine:** Intel Xeon, 8 vCPUs, 15 GiB, Debian 13, kernel 6.12.
- **Settings:** `hyperfine --warmup 3 --runs 7`, warm cache, stdout to `/dev/null`. Median wall-clock ms over the 7 runs; speedup is rg median / fang median.
- **Raw output:** [`bench/results/2026-12-23-v0.2.3-hyperfine.txt`](bench/results/2026-12-23-v0.2.3-hyperfine.txt). Per-run exports: [`bench/results/hyperfine-json-v0.2.3/`](bench/results/hyperfine-json-v0.2.3/). Chart script: [`bench/chart_v0.2.3.py`](bench/chart_v0.2.3.py). The previous sweep is kept in [`bench/results/2026-12-20-v0.2.0-hyperfine.txt`](bench/results/2026-12-20-v0.2.0-hyperfine.txt) and [`bench/results/hyperfine-json-main-perf/`](bench/results/hyperfine-json-main-perf/). The earlier `v0.2.0` release-binary sweep is kept in [`bench/results/hyperfine-json-v0.2.0/`](bench/results/hyperfine-json-v0.2.0/) and [`bench/results/2026-12-20-v0.2.0-release-hyperfine.txt`](bench/results/2026-12-20-v0.2.0-release-hyperfine.txt). Previous chart script: [`bench/chart_v0.2.0.py`](bench/chart_v0.2.0.py).

| Workload | rg 16.0.0 | fang v0.2.3 | vs rg |
|---|---:|---:|---:|
| `PM_RESUME` | 158.73 ms | 111.44 ms | **1.42x** |
| `-n PM_RESUME` | 164.67 ms | 110.40 ms | **1.49x** |
| `-n -i PM_RESUME` | 179.55 ms | 122.77 ms | **1.46x** |
| `--files` | 44.49 ms | 17.62 ms | **2.52x** |
| `PM_RESUME\|PM_SUSPEND\|PM_HIBERNATE\|PM_RESTORE` | 183.59 ms | 122.54 ms | **1.50x** |
| 16 literals | 183.14 ms | 125.66 ms | **1.46x** |
| 32 literals | 180.62 ms | 141.24 ms | **1.28x** |
| 32 literals `-i` | 547.00 ms | 206.10 ms | **2.65x** |
| `\b\w{10,}\b` | 1,080.43 ms | 594.30 ms | **1.82x** |
| `-P '(?<=EXPORT_SYMBOL\()\w+'` | 3,463.37 ms | 110.84 ms | **31.25x** |
| `-P '(?<=CONFIG_)[A-Z0-9_]+'` | 1,294.17 ms | 120.70 ms | **10.72x** |
| `-P '(\w+)\s*==\s*\1'` | 698.77 ms | 204.50 ms | **3.42x** |

fang is faster on 12 of the 12 workloads. In the `v0.2.0` release sweep, 32 literals was 0.98x and `\b\w{10,}\b` was 0.70x.

### Independent generalization workloads

Three workloads that were not in the 12-row table, same corpus, machine, and settings (`hyperfine --warmup 3 --runs 7`, warm-cache medians). These were not rerun for v0.2.3; the table remains labeled `fang v0.2.2`:

| Workload | rg 16.0.0 | fang v0.2.2 | vs rg |
|---|---:|---:|---:|
| Indep 32 literals | 220.47 ms | 146.42 ms | **1.51x** |
| `\b\w{6,12}\b` | 1,007.07 ms | 501.14 ms | **2.01x** |
| `\d{4,}` | 678.93 ms | 367.20 ms | **1.85x** |

Indep 32 literals: `spin_lock_irqsave|spin_unlock_irqrestore|mutex_lock_interruptible|rcu_read_lock|rcu_read_unlock|kfree_skb|consume_skb|alloc_skb|skb_put_data|netif_rx|netdev_err|netdev_info|dev_queue_xmit|sock_create_kern|inode_lock|dput_parent|filp_open|vfs_read|vfs_write|seq_printf|proc_create|sysfs_create_file|kobject_put|schedule_work|queue_work|cancel_work_sync|wait_event_interruptible|wake_up_interruptible|mod_timer|del_timer_sync|hrtimer_start|task_struct`

Literal sets:

- 16 literals: `GFP_KERNEL|GFP_ATOMIC|GFP_NOWAIT|GFP_DMA|GFP_HIGHUSER|KMALLOC_NORMAL|SLAB_PANIC|SLAB_RECLAIM_ACCOUNT|PAGE_SHIFT|PAGE_MASK|VM_READ|VM_WRITE|VM_EXEC|VM_SHARED|ZONE_NORMAL|ZONE_DMA`
- 32 literals: `GFP_KERNEL|GFP_ATOMIC|GFP_NOWAIT|GFP_DMA|GFP_HIGHUSER|KMALLOC_NORMAL|SLAB_PANIC|SLAB_RECLAIM_ACCOUNT|PAGE_SHIFT|PAGE_MASK|VM_READ|VM_WRITE|VM_EXEC|VM_SHARED|ZONE_NORMAL|ZONE_DMA|NR_FREE_PAGES|PG_locked|PG_dirty|PG_uptodate|PG_writeback|PG_referenced|PG_active|PG_slab|PageLocked|PageDirty|PageUptodate|PageWriteback|PageAnon|folio_test_locked|folio_test_dirty|folio_mark_dirty`

On every workload, rg and fang returned the same exit code and the same matching lines.

## fang v0.2.3 on golang/go, with instantgrep v0.0.7 (2026-12-23)

Same golang/go comparison as 2026-12-20, rerun on fang v0.2.3. The 2026-12-20 run used fang v0.2.2.

- **fang binary:** sha256 `f3467e7adece9614cbcb6757a29fd4fffbbd6804e56e3f4b139a3fa9d593f5d2`, built from main `43ea8a259dc6e4d42f2c92b5e429c2a030ae9fe0`. It reports `fang 0.2.3 (rattle)`.
- **ripgrep:** `/workspace/fang-bench/bin/rg`, ripgrep 16.0.0 (rev `669cb4c755`).
- **instantgrep:** GrowlyX/instantgrep v0.0.7, commit `b8cf3ff6`, shipped daemon binary `instantgrep-daemon`, which reloads its index on each query. Its index on this corpus was built 2026-12-20 (build 5:24.49, 55 MB on disk, peak resident 2,407,484 KB) and was not rebuilt.
- **Corpus:** golang/go at `203c30e5a71d`, 16,818 tracked files, 207 MB. Each command runs inside the checkout with path `.`.
- **Machine:** Intel Xeon, 8 vCPUs, 15 GiB, Debian 13.
- **Settings:** `hyperfine --warmup 3 --runs 7`, warm cache, stdout discarded by hyperfine default. Medians of the 7 per-run wall-clock times and of `memory_peak_resident` (MiB = bytes / 1,048,576). Multiples are rg median / fang median.
- **Raw output:** [`bench/results/hyperfine-json-go-v0.2.3/`](bench/results/hyperfine-json-go-v0.2.3/): hyperfine JSON, text log, run script, output-agreement record, and gzipped stdout of each tool.

| Workload | rg 16.0.0 | fang v0.2.3 | instantgrep v0.0.7 | faster vs rg | rg peak ram | fang peak ram | instantgrep peak ram | less ram vs rg |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `-n -e gogo` | 31.79 ms | 20.73 ms | 12,652.07 ms | **1.53x** | 10.56 MiB | 8.04 MiB | 2,388.96 MiB | **1.31x** |
| `-n -e runtime` | 30.89 ms | 26.75 ms | 12,029.30 ms | **1.15x** | 11.31 MiB | 9.84 MiB | 2,389.66 MiB | **1.15x** |
| `-n -i -e runtime` | 34.78 ms | 24.28 ms | 11,930.56 ms | **1.43x** | 11.35 MiB | 9.66 MiB | 2,389.50 MiB | **1.18x** |
| `-n -e 'gogo\|goready\|gosched'` | 30.79 ms | 23.52 ms | — | **1.31x** | 10.85 MiB | 8.01 MiB | — | **1.35x** |

The dash means instantgrep was not timed on that alternation, same as on 2026-12-20.

Every measured run exited 0. fang and rg printed the same matching lines on all 4 workloads (108, 25,471, 26,207 and 163 lines). instantgrep printed fewer: 93, 18,052, 18,602 and 147 lines, all of them present in rg's output. Those are the same counts as the 2026-12-20 check.

## fang v0.2.3 on golang/go, with bgrep 0.1.9 (2026-12-25)

Same four golang/go workloads as the 2026-12-23 table, rerun with bgrep 0.1.9, fang v0.2.3, and ripgrep 16.0.0 together. The picture's golang/go half is still the 2026-12-23 instantgrep comparison, and it does not show bgrep.

- **fang binary:** sha256 `f3467e7adece9614cbcb6757a29fd4fffbbd6804e56e3f4b139a3fa9d593f5d2`. It reports `fang 0.2.3 (rattle)`.
- **ripgrep:** ripgrep 16.0.0 (rev `669cb4c755`).
- **bgrep 0.1.9:** sha256 `6136bd55dc6ff473388241ff0c4adbd2a6dc852f89e6a38fc9e0ce95c330359c`. Default invocation, cache off.
- **Corpus:** golang/go at `203c30e5a71d9c7be4c271af79364a1120c6c541`, 16,818 tracked files, 207 MB. Each command runs inside the checkout with path `.`.
- **Settings:** `hyperfine --warmup 3 --runs 7`, warm cache. Medians of the 7 per-run wall-clock times and of `memory_peak_resident` (MiB = bytes / 1,048,576).
- **Raw output:** [`bench/results/go-bgrep-dec25/`](bench/results/go-bgrep-dec25/), including gzipped stdout.

| Workload | fang v0.2.3 | ripgrep 16.0.0 | bgrep 0.1.9 | fang peak ram | ripgrep peak ram | bgrep peak ram |
|---|---:|---:|---:|---:|---:|---:|
| `-n -e gogo` | 22.98 ms | 41.46 ms | 27.05 ms | 8.41 MiB | 10.79 MiB | 11.38 MiB |
| `-n -e runtime` | 25.60 ms | 38.83 ms | 24.62 ms | 9.34 MiB | 11.42 MiB | 12.16 MiB |
| `-n -i -e runtime` | 24.57 ms | 37.81 ms | 25.08 ms | 9.54 MiB | 11.23 MiB | 11.82 MiB |
| `-n -e 'gogo\|goready\|gosched'` | 24.41 ms | 37.57 ms | 25.70 ms | 8.18 MiB | 10.73 MiB | 11.47 MiB |

On this run, fang is faster than bgrep on 3 of 4 workloads. bgrep is faster on `-n -e runtime` (24.62 ms vs 25.60 ms). fang uses less peak ram than bgrep on all 4. Every measured run exited 0. Sorted stdout matched for fang, ripgrep, and bgrep on all 4 workloads (108, 25,471, 26,207, and 163 lines).

Three later reruns of `-n -e runtime` are in [`bench/results/bgrep-recheck/`](bench/results/bgrep-recheck/). fang was faster than bgrep in all three: 26.63 ms vs 31.46 ms, 25.51 ms vs 32.07 ms, and 26.35 ms vs 33.38 ms.

## fang v0.2.2 on a 700 MB single file and microsoft/vscode (2026-12-20)

Two follow-up suites: pure single-file throughput on one ~700 MB text file, and a polyglot repo with many `.gitignore` files and non-ASCII text.

- **fang binary:** sha256 `159b11fc9062b669f0a6c84efa8a97f7c2d73b4f145378a1f8e237ffca250496`, built from `9df2285`. It reports `fang 0.2.0 (rattle)` because the version string was bumped to `0.2.1` only in the `v0.2.1` release commit `30934af`. The `src/` in `v0.2.1` differs from `9df2285` only in that version string, so the tables were labeled `fang v0.2.1`. The `src/` in `v0.2.2` differs from `9df2285` only in the version string and the `fstat(0)` stdin-detection fix (`bb82694`), which only applies when no path is given; every workload here passes an explicit path (or a file). The tables are now labeled `fang v0.2.2`.
- **ripgrep 16.0.0 binary:** rev `669cb4c755`, PCRE2 10.45, sha256 `a60f4ad2206cb0234c077d9789231fd8a0f9895ff2e2dbbb3d2c944dc14b2613`.
- **Machine:** Intel Xeon, 8 vCPUs, 15 GiB, Debian 13, kernel 6.12.115+.
- **Settings:** `hyperfine --warmup 3 --runs 7`, warm cache, stdout to `/dev/null`. Median wall-clock ms over the 7 runs; speedup is rg median / fang median. Pass 2 is the primary pass on a quiet machine; pass 3 is a repeat. Peak RSS is hyperfine's median peak resident memory.
- **Raw output:** per-run `hyperfine` JSON and markdown exports, summaries, load samples, and parity checks in [`bench/results/hyperfine-json-gap/`](bench/results/hyperfine-json-gap/). Scripts: [`bench/scripts/gap/`](bench/scripts/gap/).

### 700 MB single file

Corpus: `big.txt`, 700,007,646 bytes, 19,320,505 lines, sha256 `de25f7b101297a2f6aab6a2941b8d527f307cb907b5240fc3a376ee6c8c5901b`. It starts with Project Gutenberg #1661 (*Adventures of Sherlock Holmes*, 607,504 bytes, UTF-8 BOM), then appends text files (no NUL in the first 8 KiB) from `linux/Documentation`, `microsoft/vscode` (`efda38e70c05`), `golang/go` (`203c30e5a71d`), and `torvalds/linux` (`a7074f67f842`), 75,894 files in all, with no truncation. It is not pure UTF-8 (invalid sequences are present) and has no NUL bytes; the longest line is 1,377,207 bytes. Rebuild it with [`bench/scripts/gap/build_bigfile.py`](bench/scripts/gap/build_bigfile.py); a rebuild from the pinned inputs reproduced the sha256 above.

| Workload | rg pass 2 | fang pass 2 | vs rg pass 2 | rg pass 3 | fang pass 3 | vs rg pass 3 | peak RSS rg / fang (pass 2) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `'Sherlock Holmes'` | 191.53 ms | 27.32 ms | **7.01x** | 186.42 ms | 23.96 ms | **7.78x** | 706.9 MB / 6.2 MB |
| `-i 'Sherlock Holmes'` | 257.52 ms | 35.05 ms | **7.35x** | 229.30 ms | 27.12 ms | **8.46x** | 707.1 MB / 6.5 MB |
| 5-literal alternation | 243.74 ms | 29.12 ms | **8.37x** | 232.83 ms | 33.88 ms | **6.87x** | 707.1 MB / 6.4 MB |
| `-n 'Sherlock Holmes'` | 225.61 ms | 29.67 ms | **7.60x** | 203.13 ms | 28.80 ms | **7.05x** | 706.9 MB / 6.2 MB |
| `\b\w{10,}\b` | 2731.23 ms | 237.38 ms | **11.51x** | 2681.93 ms | 237.78 ms | **11.28x** | 713.0 MB / 446.0 MB |
| `-P '(?<=Mr\.\s)Holmes'` | 958.43 ms | 28.91 ms | **33.16x** | 920.14 ms | 29.84 ms | **30.84x** | 707.1 MB / 6.2 MB |

5-literal alternation (S3): `'Sherlock Holmes|John Watson|Irene Adler|Inspector Lestrade|Professor Moriarty'`.

fang is faster on 6 of the 6 workloads in both passes. Stdout was byte-identical between rg and fang on all 6. On the five literal and PCRE2 workloads, fang's peak RSS is 6.2–6.5 MB and rg's is 706.9–707.1 MB, because fang splits a large file into chunks searched across threads while rg scans a single file single-threaded. On `\b\w{10,}\b`, which prints 7,108,975 matching lines, fang's peak RSS is 446.0 MB and rg's is 713.0 MB.

### microsoft/vscode

Corpus: `git clone --depth 1 https://github.com/microsoft/vscode.git` at `281d13b6dbb0010824c5a15b782d9f71639e9008` (2026-12-20), unmodified. 21,741 files, 383,895,337 bytes, 7,710,048 lines, 33 `.gitignore` files, 3,327 files with non-ASCII bytes (2,986 valid UTF-8, 341 not), 337 binary files. `--files` lists 21,082. Every command passes an explicit `.`.

| Workload | rg pass 2 | fang pass 2 | vs rg pass 2 | rg pass 3 | fang pass 3 | vs rg pass 3 | peak RSS rg / fang (pass 2) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `createTextModel` | 54.53 ms | 30.64 ms | **1.78x** | 46.32 ms | 28.57 ms | **1.62x** | 15.8 MB / 30.7 MB |
| `-n -i 'createtextmodel'` | 60.97 ms | 31.68 ms | **1.92x** | 51.38 ms | 29.09 ms | **1.77x** | 15.9 MB / 33.2 MB |
| `--files` | 22.91 ms | 5.78 ms | **3.96x** | 22.63 ms | 5.34 ms | **4.23x** | 9.6 MB / 3.7 MB |
| 32-literal alternation | 71.94 ms | 48.09 ms | **1.50x** | 73.66 ms | 43.31 ms | **1.70x** | 17.6 MB / 31.3 MB |
| `\b\w{10,}\b` | 225.12 ms | 126.37 ms | **1.78x** | 209.83 ms | 118.16 ms | **1.78x** | 118.8 MB / 126.3 MB |
| `-P '(?<=export interface )\w+'` | 513.46 ms | 31.34 ms | **16.39x** | 503.43 ms | 28.55 ms | **17.63x** | 15.7 MB / 31.5 MB |

32-literal alternation (V4): `createTextModel|ITextModel|TextModelService|IEditorService|IInstantiationService|DisposableStore|Emitter|CancellationToken|ICodeEditor|IModelService|IConfigurationService|IWorkbenchLayoutService|IContextKeyService|ICommandService|INotificationService|IFileService|ILogService|IStorageService|IThemeService|IKeybindingService|registerAction2|RunOnceScheduler|MutableDisposable|DisposableMap|Event\.None|URI\.file|onDidChange|IQuickInputService|IProgressService|ILabelService|IOpenerService|IExtensionService`.

fang is faster on 6 of the 6 workloads in both passes. On all 6, rg and fang returned the same exit code, line count, byte count, sorted `-c` counts (or sorted `--files` list), and sorted stdout sha256. Raw stdout order differs because both tools print directory results in nondeterministic parallel order.

### Reproducing the gap suites

```bash
# 700 MB single file: SRC_DIR holds sherlock.txt, linux/, vscode/, go/ as listed in the script
mkdir -p gapbench/corpora
python3 bench/scripts/gap/build_bigfile.py SRC_DIR gapbench/corpora/big.txt
sha256sum gapbench/corpora/big.txt   # de25f7b1...c5901b

# vscode
git clone https://github.com/microsoft/vscode.git gapbench/vscode
git -C gapbench/vscode checkout 281d13b6dbb0010824c5a15b782d9f71639e9008

# time both tools (RG_BIN / FANG_BIN override the binaries)
bash bench/scripts/gap/run_bench.sh gapbench gapbench/results/pass
GAP_BENCH_DIR=gapbench python3 bench/scripts/gap/parity.py
GAP_BENCH_DIR=gapbench python3 bench/scripts/gap/parity_sorted.py
python3 bench/scripts/gap/summarize.py gapbench/results/pass
```

### Earlier single-file PCRE2 run

| Workload | rg 16.0.0 | fang 0.2.0 | vs rg |
|---|---:|---:|---:|
| Sherlock: `-P 'Holmes(?= was)'` | 2.02 ms | 0.63 ms | **3.24x** |

### Full Unicode (`\w`, `\b`, `\d`, `\s`, `-i`)

Earlier single-file runs, `hyperfine`:

| Workload | rg 16.0.0 | fang 0.2.0 | vs rg |
|---|---:|---:|---:|
| Sherlock: `\b\w{10,}\b` | 29.71 ms | 7.80 ms | **3.81x** |
| Multilingual UTF-8: `-i café` | 111.61 ms | 17.48 ms | **6.39x** |
| Multilingual UTF-8: `\d+` | 310.60 ms | 121.83 ms | **2.55x** |

### Pure-Rattle compressed-file search (`-z/--search-zip`)

`fang -z` decodes `.gz`, `.bz2`, `.zst`, `.xz`, `.lzma`, `.br`, `.lz4`, and `.Z` completely in-process in pure Rattle with full CRC/xxHash checksum verification and zero external CLI dependencies:

- **Wins vs `rg -z`:** `.bz2` (**3.9x**), 100-file `.gz` directory (**2.0x**), mixed archive directory (**1.13x**), 50 MB `.gz` (**1.1x**).
- **Trails vs `rg -z`:** single-file 50 MB `.zst`, `.xz`, and `.br` where `rg -z` shells out to native C/assembly CLI decompressors (`zstd`, `xz`, `brotli`).

---

## v0.1.0 baseline (2026-12-19, BurntSushi warm & cold cache)

Raw hyperfine output: [`bench/results/2026-12-19-hyperfine.txt`](bench/results/2026-12-19-hyperfine.txt). Per-run exports: [`bench/results/hyperfine-json/`](bench/results/hyperfine-json/).

## Summary

| Suite | Cache | fang faster | Speedup range (rg median / fang median) |
|---|---|---:|---:|
| BurntSushi torvalds/linux, 10 commands | warm | 10/10 | 1.30x–2.55x |
| BurntSushi torvalds/linux, 10 commands | cold | 10/10 | 1.05x–2.23x |
| 157 MB single file, 14 commands | warm | 14/14 | 3.24x–12.19x |
| 157 MB single file, 14 commands | cold | 14/14 | 1.21x–3.36x |

The cold-cache lead on the Linux tree is small: on the 9 commands that read file contents, fang is 1.05x–1.09x faster than rg. Both tools spend most of that time waiting on disk reads. `--files` reads no file contents, so it stays at 2.23x cold.

## Hardware and software

| Item | Value |
|---|---|
| CPU | Intel(R) Xeon(R) Processor, 8 vCPUs (1 thread per core, KVM guest), AVX2 |
| RAM | 15 GiB |
| OS | Debian GNU/Linux 13 (trixie), kernel 6.12.115+ |
| Storage | ext4 on a virtio disk |
| fang | 0.1.0 (rattle), static-pie, 940,704 bytes (~919 KiB) |
| ripgrep | 16.0.0 (rev 669cb4c755), static-pie, 5,220,648 bytes (5.22 MB) |
| hyperfine | 2.0.0 |
| Linux tree | shallow clone of torvalds/linux at `a7074f67f842`, 97,399 tracked files, 2.1 GB on disk |
| Single file | `corpus.txt`, 157,306,046 bytes, sha256 `a6489cd66702a35fe6ac723b684016e63ca6d0b20856018166e371e0c63fdac6` |

Both binaries were on `PATH` as `rg` and `fang`. Stdout went to `/dev/null` (hyperfine's default).

### The single-file corpus

This is not the ~13 GB OpenSubtitles file used in the ripgrep README. It was rebuilt from the recipe in [`bench/results/2026-12-19-burntsushi-bench.txt`](bench/results/2026-12-19-burntsushi-bench.txt), because the original file was no longer on disk:

1. Start with Project Gutenberg's *Adventures of Sherlock Holmes*, `https://www.gutenberg.org/files/1661/1661-0.txt` (607,504 bytes, starts with a UTF-8 BOM).
2. Append text files from `linux/Documentation`, `microsoft/vscode` (`efda38e70c05`), `golang/go` (`203c30e5a71d`), `BurntSushi/ripgrep` (`3e85c6c148fd`) and the linux source, in that order, skipping files with a NUL byte in the first 8 KiB.
3. Truncate to 157,306,046 bytes.

The size, the BOM and the longest line (357,743 bytes) match the earlier log. Two line counts do not: `[A-Za-z]{30}` gives 25,283 lines here vs 25,289 before, and `the` gives 328,193 vs 328,153. So the rebuild is close to, but not byte-identical with, the earlier corpus.

## How to reproduce

Get the corpora:

```bash
git clone --depth 1 https://github.com/torvalds/linux.git
# build corpus.txt as described above, or use any large text file and adjust the name
```

Warm cache, one command at a time. Run from inside the linux checkout for the tree commands. Swap in each command from the tables below:

```bash
cd linux
hyperfine --warmup 3 --runs 7 \
  -n rg   "rg -n -i PM_RESUME ." \
  -n fang "fang -n -i PM_RESUME ."

cd ..
hyperfine --warmup 3 --runs 7 \
  -n rg   "rg 'Sherlock Holmes' corpus.txt" \
  -n fang "fang 'Sherlock Holmes' corpus.txt"
```

Cold cache, no root. [`bench/evict_cache.py`](bench/evict_cache.py) calls `posix_fadvise(POSIX_FADV_DONTNEED)` on the corpus files. hyperfine runs `--prepare` before every measured run of each command, so each run starts with the files evicted:

```bash
cd linux
hyperfine --runs 5 \
  --prepare 'python3 ../bench/evict_cache.py --tree .' \
  -n rg   "rg -n -i PM_RESUME ." \
  -n fang "fang -n -i PM_RESUME ."

cd ..
hyperfine --runs 5 \
  --prepare 'python3 bench/evict_cache.py corpus.txt' \
  -n rg   "rg 'Sherlock Holmes' corpus.txt" \
  -n fang "fang 'Sherlock Holmes' corpus.txt"
```

Cold cache, with root, using the kernel's cache drop instead:

```bash
cd linux
hyperfine --runs 5 \
  --prepare 'sync && echo 3 | sudo tee /proc/sys/vm/drop_caches > /dev/null' \
  -n rg   "rg -n -i PM_RESUME ." \
  -n fang "fang -n -i PM_RESUME ."
```

Checking that eviction works: on this machine, `mincore` showed the 157 MB file 38,405/38,405 pages resident when warm and 0/38,405 after `POSIX_FADV_DONTNEED`. On the Linux tree, `rg PM_RESUME .` took about 150 ms warm, 1,056 ms after the `fadvise` eviction and 1,130 ms after `drop_caches`. Some filesystems and container setups ignore `fadvise` hints; if a run right after eviction is as fast as a warm run, use `drop_caches`.

## BurntSushi torvalds/linux, warm cache

Commands from the ripgrep README and `benchsuite/benchsuite`. Run inside the checkout with path `.`. 3 warmups, 7 runs. Median ± standard deviation.

| Command | rg median | fang median | vs rg | parity |
|---|---:|---:|---:|---|
| `rg PM_RESUME .` | 149.46 ± 3.02 ms | 88.88 ± 11.35 ms | 1.68x | same lines |
| `rg -n PM_RESUME .` | 149.09 ± 3.59 ms | 88.47 ± 1.84 ms | 1.69x | same lines |
| `rg -n -i PM_RESUME .` | 163.82 ± 2.08 ms | 97.22 ± 1.01 ms | 1.69x | same lines |
| `rg -n '[A-Z]+_RESUME' .` | 153.16 ± 15.05 ms | 91.11 ± 7.34 ms | 1.68x | same lines |
| `rg -n -w PM_RESUME .` | 153.20 ± 5.47 ms | 89.01 ± 2.87 ms | 1.72x | same lines |
| `rg -n -w '[A-Z]+_SUSPEND' .` | 154.49 ± 2.69 ms | 91.91 ± 12.72 ms | 1.68x | same lines |
| `rg -uuu -tc -n -w '[A-Z]+_SUSPEND' .` | 114.79 ± 3.56 ms | 88.54 ± 3.36 ms | 1.30x | same lines |
| `rg -n 'ERR_SYS\|PME_TURN_OFF\|LINK_REQ_RST\|CFG_BME_EVT' .` | 165.92 ± 3.04 ms | 121.66 ± 4.41 ms | 1.36x | same lines |
| `rg -n -i 'ERR_SYS\|PME_TURN_OFF\|LINK_REQ_RST\|CFG_BME_EVT' .` | 191.21 ± 1.37 ms | 136.86 ± 24.76 ms | 1.40x | same lines |
| `rg --files .` | 40.75 ± 1.11 ms | 16.01 ± 0.43 ms | 2.55x | same lines |

**10/10 faster**, 1.30x–2.55x.

## 157 MB single file, warm cache

3 warmups, 7 runs. Median ± standard deviation.

| Command | rg median | fang median | vs rg | parity |
|---|---:|---:|---:|---|
| `rg 'Sherlock Holmes' corpus.txt` | 31.81 ± 0.29 ms | 3.72 ± 0.49 ms | 8.55x | OK |
| `rg -n 'Sherlock Holmes' corpus.txt` | 32.99 ± 1.36 ms | 3.93 ± 0.19 ms | 8.39x | OK |
| `rg -i 'Sherlock Holmes' corpus.txt` | 39.66 ± 0.53 ms | 4.06 ± 0.91 ms | 9.76x | OK |
| `rg -n -i 'Sherlock Holmes' corpus.txt` | 46.59 ± 0.66 ms | 6.82 ± 0.60 ms | 6.83x | OK |
| `rg -n -w 'Sherlock Holmes' corpus.txt` | 34.03 ± 1.00 ms | 3.98 ± 0.17 ms | 8.55x | DIFF (91/84 lines) |
| `rg -n 'Sherlock Holmes\|John Watson\|Irene Adler\|Inspector Lestrade\|Professor Moriarty' corpus.txt` | 43.65 ± 0.45 ms | 6.34 ± 1.25 ms | 6.88x | OK |
| `rg 'Sherlock Holmes\|John Watson\|Irene Adler\|Inspector Lestrade\|Professor Moriarty' corpus.txt` | 41.01 ± 0.27 ms | 6.22 ± 0.79 ms | 6.59x | OK |
| `rg -n -i 'Sherlock Holmes\|John Watson\|Irene Adler\|Inspector Lestrade\|Professor Moriarty' corpus.txt` | 89.07 ± 0.92 ms | 7.31 ± 1.03 ms | 12.19x | OK |
| `rg -n '\w+\s+Holmes\s+\w+' corpus.txt` | 38.10 ± 0.15 ms | 4.31 ± 1.12 ms | 8.83x | DIFF (126/135 lines) |
| `rg -n '\w{5}\s+\w{5}\s+\w{5}\s+\w{5}\s+\w{5}\s+\w{5}\s+\w{5}' corpus.txt` | 347.98 ± 1.29 ms | 96.06 ± 19.01 ms | 3.62x | OK |
| `rg -w 'Sherlock [A-Z]\w+' corpus.txt` | 37.66 ± 0.56 ms | 4.88 ± 0.69 ms | 7.72x | DIFF (91/90 lines) |
| `rg -w '[A-Z]\w+ Sherlock [A-Z]\w+' corpus.txt` | 35.78 ± 0.47 ms | 4.23 ± 0.55 ms | 8.46x | OK |
| `rg '[A-Za-z]{30}' corpus.txt` | 329.14 ± 3.79 ms | 101.50 ± 4.30 ms | 3.24x | OK |
| `rg 'the' corpus.txt` | 84.30 ± 9.73 ms | 21.08 ± 2.31 ms | 4.00x | OK |

**14/14 faster**, 3.24x–12.19x. **11/14** byte-for-byte identical to rg.

## Cold cache

5 runs each, corpus evicted before every run with `bench/evict_cache.py`. Median ± standard deviation.

### torvalds/linux, cold

| Command | rg median | fang median | vs rg |
|---|---:|---:|---|
| `rg PM_RESUME .` | 1018.10 ± 14.91 ms | 957.21 ± 15.64 ms | 1.06x |
| `rg -n PM_RESUME .` | 1023.17 ± 14.65 ms | 967.46 ± 8.00 ms | 1.06x |
| `rg -n -i PM_RESUME .` | 1030.33 ± 21.75 ms | 956.92 ± 1.55 ms | 1.08x |
| `rg -n '[A-Z]+_RESUME' .` | 1001.74 ± 25.58 ms | 954.95 ± 10.84 ms | 1.05x |
| `rg -n -w PM_RESUME .` | 1005.26 ± 10.51 ms | 949.42 ± 12.60 ms | 1.06x |
| `rg -n -w '[A-Z]+_SUSPEND' .` | 999.78 ± 3.21 ms | 940.33 ± 16.25 ms | 1.06x |
| `rg -uuu -tc -n -w '[A-Z]+_SUSPEND' .` | 830.65 ± 15.03 ms | 783.70 ± 4.54 ms | 1.06x |
| `rg -n 'ERR_SYS\|PME_TURN_OFF\|LINK_REQ_RST\|CFG_BME_EVT' .` | 1008.21 ± 6.49 ms | 950.62 ± 12.41 ms | 1.06x |
| `rg -n -i 'ERR_SYS\|PME_TURN_OFF\|LINK_REQ_RST\|CFG_BME_EVT' .` | 1040.09 ± 30.77 ms | 957.66 ± 13.69 ms | 1.09x |
| `rg --files .` | 43.41 ± 0.86 ms | 19.46 ± 0.47 ms | 2.23x |

### 157 MB single file, cold

| Command | rg median | fang median | vs rg |
|---|---:|---:|---|
| `rg 'Sherlock Holmes' corpus.txt` | 83.17 ± 2.81 ms | 52.44 ± 3.18 ms | 1.59x |
| `rg -n 'Sherlock Holmes' corpus.txt` | 83.29 ± 7.06 ms | 54.13 ± 7.40 ms | 1.54x |
| `rg -i 'Sherlock Holmes' corpus.txt` | 86.18 ± 8.25 ms | 62.65 ± 1.08 ms | 1.38x |
| `rg -n -i 'Sherlock Holmes' corpus.txt` | 91.00 ± 9.46 ms | 57.30 ± 6.56 ms | 1.59x |
| `rg -n -w 'Sherlock Holmes' corpus.txt` | 102.00 ± 18.38 ms | 51.36 ± 6.44 ms | 1.99x |
| `rg -n 'Sherlock Holmes\|John Watson\|Irene Adler\|Inspector Lestrade\|Professor Moriarty' corpus.txt` | 92.78 ± 12.06 ms | 66.63 ± 6.40 ms | 1.39x |
| `rg 'Sherlock Holmes\|John Watson\|Irene Adler\|Inspector Lestrade\|Professor Moriarty' corpus.txt` | 83.10 ± 3.39 ms | 68.77 ± 4.54 ms | 1.21x |
| `rg -n -i 'Sherlock Holmes\|John Watson\|Irene Adler\|Inspector Lestrade\|Professor Moriarty' corpus.txt` | 127.85 ± 12.55 ms | 57.02 ± 1.48 ms | 2.24x |
| `rg -n '\w+\s+Holmes\s+\w+' corpus.txt` | 89.84 ± 8.44 ms | 62.62 ± 7.09 ms | 1.43x |
| `rg -n '\w{5}\s+\w{5}\s+\w{5}\s+\w{5}\s+\w{5}\s+\w{5}\s+\w{5}' corpus.txt` | 391.51 ± 4.10 ms | 116.52 ± 10.44 ms | 3.36x |
| `rg -w 'Sherlock [A-Z]\w+' corpus.txt` | 80.38 ± 8.47 ms | 55.89 ± 2.62 ms | 1.44x |
| `rg -w '[A-Z]\w+ Sherlock [A-Z]\w+' corpus.txt` | 84.38 ± 13.62 ms | 56.77 ± 5.40 ms | 1.49x |
| `rg '[A-Za-z]{30}' corpus.txt` | 373.79 ± 8.81 ms | 123.90 ± 7.79 ms | 3.02x |
| `rg 'the' corpus.txt` | 129.63 ± 9.85 ms | 62.67 ± 2.87 ms | 2.07x |

## Earlier results with `bench/measure`

These used fang's own timer, `bench/measure` (7-run warm medians), not hyperfine:

- 7-repo gauntlet: 63/63 wins, median speedup 2.66x. [`bench/results/2026-12-19-multi-repo-gauntlet.txt`](bench/results/2026-12-19-multi-repo-gauntlet.txt)
- torvalds/linux, 14 agent-style commands: 14/14 wins, 1.21x–3.92x. [`bench/results/2026-12-19-linux-kernel.txt`](bench/results/2026-12-19-linux-kernel.txt)
- Earlier BurntSushi run: [`bench/results/2026-12-19-burntsushi-bench.txt`](bench/results/2026-12-19-burntsushi-bench.txt). Its Linux-tree speedups were 1.47x–2.48x; the hyperfine run above gives 1.30x–2.55x.

## Methodology and caveats

- Tables report the **median** wall-clock time over the measured runs, computed from hyperfine's exported per-run times. hyperfine's own printed summary shows the mean, so its numbers differ slightly from these tables.
- Speedup is rg median / fang median.
- **Linux tree parity ("same lines"):** with the default thread count, both tools print matches in thread-completion order, and rg prints a leading `./` when the search path is `.`. After removing that prefix and sorting, all 10 tree commands produce the same lines and the same exit code. With `-j1`, the checked commands matched rg byte-for-byte after the prefix removal.
- **Single-file parity:** 11/14 commands match rg byte-for-byte. The 3 DIFF rows are ASCII vs Unicode word boundaries and `\w`: fang treats bytes >= 128 as word bytes, so `-w` and `\w` differ next to characters such as `·` or `’`. See [PARITY.md](PARITY.md).
- Some fang runs have a wide spread (for example ± 24.76 ms on the case-insensitive 4-pattern tree search). The machine is a shared VM.
- Cold-cache numbers depend on the storage under the VM. On faster or slower disks the cold gap will differ.
- Linux x86-64 with AVX2 only.
