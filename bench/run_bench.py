#!/usr/bin/env python3
"""Verified benchmark suite: fang 0.1.0 vs ripgrep 16.0.0 (Benchmarks #1-#5)."""
import os, shutil, subprocess, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MEASURE = os.path.join(HERE, "measure")
# Override via environment. CORPUS should be a git checkout (e.g. anthropics/rattle);
# LOG is a large text file (the published numbers used a 512 MiB server log).
RG = os.environ.get("RG_BIN") or os.environ.get("RG") or shutil.which("rg") or "rg"
FANG = os.environ.get("FANG_BIN") or os.environ.get("FANG") or os.path.join(ROOT, "fang")
CORPUS = os.environ.get("CORPUS", "")
LOG = os.environ.get("LOG", "")
if not CORPUS or not LOG:
    sys.exit("set CORPUS=<git checkout dir> and LOG=<large log file> (optionally RG_BIN=..., FANG_BIN=...)")

def verify(args):
    p1 = subprocess.run([RG] + args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    p2 = subprocess.run([FANG] + args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    l1 = sorted(p1.stdout.splitlines())
    l2 = sorted(p2.stdout.splitlines())
    ok = (l1 == l2) and (p1.returncode == p2.returncode)
    return ok, len(l1), len(l2), p1.returncode, p2.returncode

def time_runs(bin_path, args, iters=7, evict=None):
    if not evict:
        subprocess.run([MEASURE, bin_path] + args, stdout=subprocess.DEVNULL)
    times, rsses = [], []
    for _ in range(iters):
        cmd = [MEASURE] + (["--evict", evict] if evict else []) + [bin_path] + args
        out = subprocess.check_output(cmd, text=True).strip().split()
        times.append(float(out[0]))
        rsses.append(int(out[1]))
    return statistics.median(times), min(times), max(rsses)

cases = [
    ("B1: 512M -j1 -F -c ULTRA_RARE", ["-j1", "-F", "-c", "ULTRA_RARE", LOG], None, 7),
    ("B1: 512M -j1 -F -c ERROR", ["-j1", "-F", "-c", "ERROR", LOG], None, 7),
    ("B2: 512M -j1 -F -c 4x -e", ["-j1", "-F", "-c", "-e", "CRITICAL", "-e", "FATAL", "-e", "PANIC", "-e", "ULTRA_RARE", LOG], None, 7),
    ("B2: 512M MT -F -c 4x -e", ["-F", "-c", "-e", "CRITICAL", "-e", "FATAL", "-e", "PANIC", "-e", "ULTRA_RARE", LOG], None, 7),
    ("B3: 59k tree --files (ignore)", ["--files", CORPUS], None, 7),
    ("B3: 59k tree --files --no-ignore", ["--files", "--no-ignore", CORPUS], None, 7),
    ("B4: 59k tree -F -c vpbroadcastb", ["-F", "-c", "vpbroadcastb", CORPUS], None, 7),
    ("B4: 59k tree -F -c 'fn main'", ["-F", "-c", "fn main", CORPUS], None, 7),
    ("B4: 59k tree -c 'fn [a-z_]+\\('", ["-c", r"fn [a-z_]+\(", CORPUS], None, 7),
    ("B5: 512M MT -F -c ULTRA_RARE", ["-F", "-c", "ULTRA_RARE", LOG], None, 7),
    ("B5: 512M MT -F -n ULTRA_RARE", ["-F", "-n", "ULTRA_RARE", LOG], None, 7),
    ("B5: 512M MT -c '[A-Z]{8,}'", ["-c", r"[A-Z]{8,}", LOG], None, 7),
    ("B5: 512M MT -c '\\bstatus=[0-9]{3}\\b'", ["-c", r"\bstatus=[0-9]{3}\b", LOG], None, 7),
    ("B5: 512M MT -F -v -c ULTRA_RARE", ["-F", "-v", "-c", "ULTRA_RARE", LOG], None, 7),
    ("B5: 512M MT -o 'CRITICAL|FATAL|PANIC'", ["-o", "CRITICAL|FATAL|PANIC", LOG], None, 7),
]

hdr = f"{'Benchmark (verified 1:1)':<42} | {'Out':>6} | {'rg med':>9} | {'fang med':>9} | {'vs rg':>7} | {'rg RSS':>7} | {'fang RSS':>8}"
print(hdr)
print("-" * len(hdr))
all_ok = True
for name, args, evict, iters in cases:
    ok, n1, n2, rc1, rc2 = verify(args)
    if not ok:
        all_ok = False
    rm, _, rrss = time_runs(RG, args, iters=iters, evict=evict)
    fm, _, frss = time_runs(FANG, args, iters=iters, evict=evict)
    ratio = rm / fm
    tag = f"{n1}L" if ok else f"DIFF({n1}/{n2})"
    print(f"{name:<42} | {tag:>6} | {rm:7.2f}ms | {fm:7.2f}ms | {ratio:6.2f}x | {rrss/1024:5.1f}MB | {frss/1024:6.1f}MB")

sys.exit(0 if all_ok else 1)
