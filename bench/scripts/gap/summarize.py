import json, sys, os, csv
# usage: summarize.py RESULTS_PASS_DIR   (parity files are read from the parent results dir)
d = sys.argv[1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
PARDIR = os.path.dirname(os.path.normpath(d))
from cases import CASES
par = {r['id']: r for r in json.load(open(os.path.join(PARDIR, 'parity.json')))}
srt = {r['id']: r for r in json.load(open(os.path.join(PARDIR, 'parity-sorted-stdout.json')))}
print(f"{'id':4} {'rg med':>9} {'rg mean±sd':>15} {'fang med':>9} {'fang mean±sd':>15} {'speedup':>8} {'rg rss MB':>9} {'fang rss MB':>11}  parity  command")
out=[]
for cid, dd, args in CASES:
    p = os.path.join(d, cid + '.json')
    if not os.path.exists(p) or os.path.getsize(p)==0: continue
    j = json.load(open(p))['results']
    by = {r['name']: r['summary'] for r in j}
    rg, fg = by['rg'], by['fang']
    rm, fm = rg['time_wall_clock']['median']*1000, fg['time_wall_clock']['median']*1000
    rmem = rg['memory_peak_resident']['median']/1e6; fmem = fg['memory_peak_resident']['median']/1e6
    pr = par[cid]; so = srt[cid]['same']
    ptxt = 'OK' if pr['counts_identical'] and so and pr['rg']['lines']==pr['fang']['lines'] and pr['rg']['bytes']==pr['fang']['bytes'] else 'MISMATCH'
    if not pr['stdout_identical']: ptxt += ' (raw order differs)' if so else ''
    print(f"{cid:4} {rm:9.2f} {rg['time_wall_clock']['mean']*1000:8.2f}±{rg['time_wall_clock']['stddev']*1000:5.2f} {fm:9.2f} {fg['time_wall_clock']['mean']*1000:8.2f}±{fg['time_wall_clock']['stddev']*1000:5.2f} {rm/fm:7.2f}x {rmem:9.1f} {fmem:11.1f}  {ptxt}  {args[:60]}")
    out.append(dict(id=cid, corpus=dd, args=args, rg_median_ms=rm, fang_median_ms=fm, speedup=rm/fm,
        rg_mean_ms=rg['time_wall_clock']['mean']*1000, rg_sd_ms=rg['time_wall_clock']['stddev']*1000,
        fang_mean_ms=fg['time_wall_clock']['mean']*1000, fang_sd_ms=fg['time_wall_clock']['stddev']*1000,
        rg_peak_rss_mb=rmem, fang_peak_rss_mb=fmem, parity=ptxt,
        rg_lines=pr['rg']['lines'], fang_lines=pr['fang']['lines'], rg_bytes=pr['rg']['bytes'], fang_bytes=pr['fang']['bytes']))
json.dump(out, open(os.path.join(d, 'summary.json'), 'w'), indent=1)
