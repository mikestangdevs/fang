#!/usr/bin/env python3
"""Parity: for each case, compare fang vs rg16 on
 (a) default stdout: exit code, wc -l, wc -c, sha256 of raw stdout (streamed, never sorted)
 (b) -c per-file matching-line counts: sha256 of LC_ALL=C sorted output (single file: the count itself)
     for --files: sha256 of LC_ALL=C sorted file list."""
import subprocess, hashlib, json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from cases import RG, FANG, CASES
BASE = os.environ.get('GAP_BENCH_DIR', os.getcwd())
def run(tool, cwd, args, extra=''):
    cmd = f"{tool} {extra} {args}".replace('  ', ' ')
    h = hashlib.sha256(); nl = 0; nb = 0
    p = subprocess.Popen(cmd, shell=True, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    for chunk in iter(lambda: p.stdout.read(1 << 20), b''):
        h.update(chunk); nl += chunk.count(b'\n'); nb += len(chunk)
    err = p.stderr.read(); rc = p.wait()
    return dict(cmd=cmd, rc=rc, lines=nl, bytes=nb, sha256=h.hexdigest(), stderr=err.decode(errors='replace')[:300])
def sorted_sha(tool, cwd, args, flag):
    cmd = f"{tool} {flag} {args} | LC_ALL=C sort | sha256sum"
    out = subprocess.run(cmd, shell=True, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    return out.stdout.split()[0]
res = []
for cid, d, args in CASES:
    cwd = f'{BASE}/{d}'
    r = run(RG, cwd, args); f = run(FANG, cwd, args)
    if args.startswith('--files'):
        rc_ = sorted_sha(RG, cwd, args, ''); fc_ = sorted_sha(FANG, cwd, args, ''); kind = 'sorted --files list'
    else:
        rc_ = sorted_sha(RG, cwd, args, '-c'); fc_ = sorted_sha(FANG, cwd, args, '-c'); kind = 'sorted -c counts'
    ok_out = (r['rc'], r['lines'], r['bytes'], r['sha256']) == (f['rc'], f['lines'], f['bytes'], f['sha256'])
    ok_c = rc_ == fc_
    row = dict(id=cid, args=args, rg=r, fang=f, count_kind=kind, rg_count_sha=rc_, fang_count_sha=fc_,
               stdout_identical=ok_out, counts_identical=ok_c, parity='OK' if ok_out and ok_c else 'MISMATCH')
    res.append(row)
    print(f"{cid} {args}: rg rc={r['rc']} {r['lines']} lines {r['bytes']} B sha={r['sha256'][:12]} | fang rc={f['rc']} {f['lines']} lines {f['bytes']} B sha={f['sha256'][:12]} | {kind} rg={rc_[:12]} fang={fc_[:12]} => {row['parity']}", flush=True)
    if r['stderr'] or f['stderr']: print('   stderr rg:', r['stderr'].strip(), '| fang:', f['stderr'].strip())
json.dump(res, open(f'{BASE}/results/parity.json', 'w'), indent=1)
