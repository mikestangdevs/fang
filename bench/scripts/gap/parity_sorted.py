#!/usr/bin/env python3
"""Extra check for directory searches: sha256 of LC_ALL=C sorted stdout (order-independent set equality)."""
import subprocess, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from cases import RG, FANG, CASES
BASE = os.environ.get('GAP_BENCH_DIR', os.getcwd())
out = []
for cid, d, args in CASES:
    cwd = f'{BASE}/{d}'
    hs = []
    for t in (RG, FANG):
        p = subprocess.run(f"{t} {args} | LC_ALL=C sort | sha256sum", shell=True, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        hs.append(p.stdout.split()[0])
    row = dict(id=cid, args=args, rg_sorted_stdout_sha256=hs[0], fang_sorted_stdout_sha256=hs[1], same=hs[0] == hs[1])
    out.append(row); print(cid, hs[0][:16], hs[1][:16], 'SAME' if row['same'] else 'DIFF', flush=True)
json.dump(out, open(f'{BASE}/results/parity-sorted-stdout.json', 'w'), indent=1)
