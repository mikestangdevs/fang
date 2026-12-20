# Benchmarks

fang 0.2.1 vs ripgrep 16.0.0 (PCRE2 10.45 JIT), measured with [hyperfine](https://github.com/sharkdp/hyperfine) 2.0.0.

![fang v0.2.1 vs ripgrep 16.0.0 on torvalds/linux](bench/results/fang-vs-rg-linux.png)

## fang v0.2.1 on torvalds/linux (2026-12-20)

- **fang binary:** the code released as `v0.2.1`, with the zero-alloc strided `UniClassRun` and `SlimTeddy4` cost-model changes. Built from source on `main` before the release with `rattle-run -O3 --build-only`; the measured build reports `fang 0.2.0 (rattle)` because the version string was bumped to `0.2.1` only for the release. The `src/` in `v0.2.1` differs from the measured source only in that version string. The `v0.2.0` release binary (sha256 `3e8a075ce5d22a3ead1a50cc468c81e940e688385394da84c130e98122bf3c6d`) predates these changes.
- **ripgrep 16.0.0 binary:** `5,220,648 bytes` (5.22 MB), static-pie Linux x86-64.
- **Corpus:** shallow clone of torvalds/linux at `a7074f67f842`, 97,399 tracked files, 2.1 GB on disk. Each command runs inside the checkout with path `.`.
- **Machine:** Intel Xeon, 8 vCPUs, 15 GiB, Debian 13, kernel 6.12.
- **Settings:** `hyperfine --warmup 3 --runs 7`, warm cache, stdout to `/dev/null`. Median wall-clock ms over the 7 runs; speedup is rg median / fang median.
- **Raw output:** [`bench/results/2026-12-20-v0.2.0-hyperfine.txt`](bench/results/2026-12-20-v0.2.0-hyperfine.txt). Per-run exports: [`bench/results/hyperfine-json-main-perf/`](bench/results/hyperfine-json-main-perf/). The earlier `v0.2.0` release-binary sweep is kept in [`bench/results/hyperfine-json-v0.2.0/`](bench/results/hyperfine-json-v0.2.0/) and [`bench/results/2026-12-20-v0.2.0-release-hyperfine.txt`](bench/results/2026-12-20-v0.2.0-release-hyperfine.txt). Chart script: [`bench/chart_v0.2.0.py`](bench/chart_v0.2.0.py).

| Workload | rg 16.0.0 | fang v0.2.1 | vs rg |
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

fang is faster on 12 of the 12 workloads. In the `v0.2.0` release sweep, 32 literals was 0.98x and `\b\w{10,}\b` was 0.70x.

### Independent generalization workloads

Three workloads that were not in the 12-row table, same corpus, machine, and settings (`hyperfine --warmup 3 --runs 7`, warm-cache medians):

| Workload | rg 16.0.0 | fang v0.2.1 | vs rg |
|---|---:|---:|---:|
| Indep 32 literals | 220.47 ms | 146.42 ms | **1.51x** |
| `\b\w{6,12}\b` | 1,007.07 ms | 501.14 ms | **2.01x** |
| `\d{4,}` | 678.93 ms | 367.20 ms | **1.85x** |

Indep 32 literals: `spin_lock_irqsave|spin_unlock_irqrestore|mutex_lock_interruptible|rcu_read_lock|rcu_read_unlock|kfree_skb|consume_skb|alloc_skb|skb_put_data|netif_rx|netdev_err|netdev_info|dev_queue_xmit|sock_create_kern|inode_lock|dput_parent|filp_open|vfs_read|vfs_write|seq_printf|proc_create|sysfs_create_file|kobject_put|schedule_work|queue_work|cancel_work_sync|wait_event_interruptible|wake_up_interruptible|mod_timer|del_timer_sync|hrtimer_start|task_struct`

Literal sets:

- 16 literals: `GFP_KERNEL|GFP_ATOMIC|GFP_NOWAIT|GFP_DMA|GFP_HIGHUSER|KMALLOC_NORMAL|SLAB_PANIC|SLAB_RECLAIM_ACCOUNT|PAGE_SHIFT|PAGE_MASK|VM_READ|VM_WRITE|VM_EXEC|VM_SHARED|ZONE_NORMAL|ZONE_DMA`
- 32 literals: `GFP_KERNEL|GFP_ATOMIC|GFP_NOWAIT|GFP_DMA|GFP_HIGHUSER|KMALLOC_NORMAL|SLAB_PANIC|SLAB_RECLAIM_ACCOUNT|PAGE_SHIFT|PAGE_MASK|VM_READ|VM_WRITE|VM_EXEC|VM_SHARED|ZONE_NORMAL|ZONE_DMA|NR_FREE_PAGES|PG_locked|PG_dirty|PG_uptodate|PG_writeback|PG_referenced|PG_active|PG_slab|PageLocked|PageDirty|PageUptodate|PageWriteback|PageAnon|folio_test_locked|folio_test_dirty|folio_mark_dirty`

On every workload, rg and fang returned the same exit code and the same matching lines.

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
