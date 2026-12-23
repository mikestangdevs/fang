#!/usr/bin/env python3
"""fang speed + memory table: torvalds/linux (12 workloads) and golang/go (4 workloads).

Layout is the grouped layout Michael accepted on Dec 23, 2026: the linux table has no
instantgrep columns; the go table puts instantgrep time with the time columns and
instantgrep peak ram with the ram columns. Each section header carries the fang
version and the date that block was run.

Usage: python3 bench/table_v0.2.3.py [go_json_dir] [out.png]
Reads hyperfine JSON from go_rerun_dir (go-rare, go-common, go-ci, go-alt).
"""
import json, statistics as st, sys
from PIL import Image, ImageDraw, ImageFont

HERE = __import__("os").path.dirname(__import__("os").path.abspath(__file__))
GO_DIR = sys.argv[1] if len(sys.argv) > 1 else __import__("os").path.join(HERE, "results", "hyperfine-json-go-v0.2.3")
OUT = sys.argv[2] if len(sys.argv) > 2 else __import__("os").path.join(HERE, "results", "fang-speed-ram-table-v0.2.3.png")

S = 2
BG = (8, 10, 14)
TEXT = (236, 239, 244)
MUTED = (150, 158, 170)
LINE = (38, 43, 52)
FANG_BG = (12, 48, 52)
FANG_FG = (94, 234, 212)
HEAD = (190, 198, 208)
SECTION = (120, 200, 190)
MULT = (232, 214, 150)

INTER = "/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

def inter(size, weight="Regular"):
    f = ImageFont.truetype(INTER, size * S)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f

def mono(size):
    return ImageFont.truetype(MONO, size * S)

def med(path, idx):
    j = json.load(open(path))
    m = j["results"][idx]["measurements"]
    t = st.median(x["time_wall_clock"]["value"] for x in m) * 1000
    r = st.median(x["memory_peak_resident"]["value"] for x in m) / 1048576
    exits = sorted(set(x.get("exit_code") for x in m))
    return t, r, exits, j["results"][idx]["command"]

def ms(v):
    return f"{v:,.2f} ms"

def mib(v):
    return f"{v:,.2f} MiB"

def mult(a, b):
    return f"{a / b:.2f}x"

# torvalds/linux, fang v0.2.3, run 2026-12-23 (bench/results/hyperfine-json-v0.2.3)
linux = [
    ("PM_RESUME", "158.73 ms", "111.44 ms", "1.42x", "13.19 MiB", "5.04 MiB", "2.62x"),
    ("-n PM_RESUME", "164.67 ms", "110.40 ms", "1.49x", "13.07 MiB", "5.04 MiB", "2.59x"),
    ("-n -i PM_RESUME", "179.55 ms", "122.77 ms", "1.46x", "13.44 MiB", "5.16 MiB", "2.60x"),
    ("--files", "44.49 ms", "17.62 ms", "2.52x", "12.57 MiB", "5.29 MiB", "2.38x"),
    ("PM_RESUME|PM_SUSPEND|PM_HIBERNATE|PM_RESTORE", "183.59 ms", "122.54 ms", "1.50x", "13.07 MiB", "5.29 MiB", "2.47x"),
    ("16 literals", "183.14 ms", "125.66 ms", "1.46x", "13.82 MiB", "7.41 MiB", "1.87x"),
    ("32 literals", "180.62 ms", "141.24 ms", "1.28x", "13.82 MiB", "7.29 MiB", "1.90x"),
    ("32 literals -i", "547.00 ms", "206.10 ms", "2.65x", "13.94 MiB", "9.29 MiB", "1.50x"),
    (r"\b\w{10,}\b", "1,080.43 ms", "594.30 ms", "1.82x", "286.58 MiB", "275.34 MiB", "1.04x"),
    (r"-P '(?<=EXPORT_SYMBOL\()\w+'", "3,463.37 ms", "110.84 ms", "31.25x", "13.44 MiB", "6.29 MiB", "2.14x"),
    (r"-P '(?<=CONFIG_)[A-Z0-9_]+'", "1,294.17 ms", "120.70 ms", "10.72x", "14.87 MiB", "7.66 MiB", "1.94x"),
    (r"-P '(\w+)\s*==\s*\1'", "698.77 ms", "204.50 ms", "3.42x", "13.69 MiB", "5.91 MiB", "2.32x"),
]

# golang/go, fang v0.2.3 rerun. instantgrep was not timed on the alternation on Dec 20; kept untimed.
go = []
raw = {}
for lab, name, ig in [("gogo", "go-rare", True), ("runtime", "go-common", True),
                      ("-i runtime", "go-ci", True), ("gogo|goready|gosched", "go-alt", False)]:
    p = f"{GO_DIR}/{name}.json"
    rt, rr, re_, rc = med(p, 0)
    ft, fr, fe, fc = med(p, 1)
    raw[name] = {"rg": (rt, rr, re_, rc), "fang": (ft, fr, fe, fc)}
    if ig:
        it, ir, ie, ic = med(p, 2)
        raw[name]["instantgrep"] = (it, ir, ie, ic)
        its, irs = ms(it), mib(ir)
    else:
        its, irs = "\u2014", "\u2014"
    go.append((lab, ms(rt), ms(ft), its, mult(rt, ft), mib(rr), mib(fr), irs, mult(rr, fr)))

if __name__ != "__main__":
    raise SystemExit

W = 1960
left = 48
right = W - 48

# Column centers measured from the accepted grouped-layout draft.
linux_cols = {"rg_t": 819.5, "fg_t": 1019.5, "sp": 1199.5, "rg_m": 1419.5, "fg_m": 1619.5, "rm": 1839.5}
go_cols = {"rg_t": 699.5, "fg_t": 859.5, "ig_t": 1029.5, "sp": 1189.5,
           "rg_m": 1359.5, "fg_m": 1519.5, "ig_m": 1699.5, "rm": 1869.5}

top = 156
sec_h = 44
head_h = 70
row_h = 58
gap = 34
foot_h = 120
H = top + sec_h + head_h + row_h*len(linux) + gap + sec_h + head_h + row_h*len(go) + foot_h

img = Image.new("RGB", (W*S, H*S), BG)
d = ImageDraw.Draw(img)

def text(xy, s, font, fill, anchor="la"):
    d.text((xy[0]*S, xy[1]*S), s, font=font, fill=fill, anchor=anchor)

def rect(box, fill):
    d.rectangle([v*S for v in box], fill=fill)

def hline(y):
    d.line([(left*S, y*S), (right*S, y*S)], fill=LINE, width=S)

text((left, 34), "fang  \u00b7  speed and memory", inter(40, "Bold"), TEXT)
text((left, 90), "multiples are ripgrep time / fang time, and ripgrep ram / fang ram  \u00b7  lower is better", inter(20, "Medium"), MUTED)

def draw_header(y, cols, fang_name, with_ig):
    heads = [
        ("rg_t", "ripgrep 16.0.0", "time", HEAD),
        ("fg_t", fang_name, "time", FANG_FG),
    ]
    if with_ig:
        heads.append(("ig_t", "instantgrep v0.0.7", "time", HEAD))
    heads += [
        ("sp", "faster", "vs ripgrep", MULT),
        ("rg_m", "ripgrep 16.0.0", "peak ram", HEAD),
        ("fg_m", fang_name, "peak ram", FANG_FG),
    ]
    if with_ig:
        heads.append(("ig_m", "instantgrep v0.0.7", "peak ram", HEAD))
    heads.append(("rm", "less ram", "vs ripgrep", MULT))
    text((left, y+28), "workload", inter(16, "Medium"), MUTED, anchor="lm")
    for key, a, b, col in heads:
        text((cols[key], y+18), a, inter(17, "SemiBold"), col, anchor="ma")
        text((cols[key], y+42), b, inter(14), MUTED, anchor="ma")

def shade(y0, y1, cols, half_f, half_m):
    for key in ("fg_t", "fg_m"):
        rect((cols[key]-half_f, y0, cols[key]+half_f, y1), FANG_BG)
    for key in ("sp", "rm"):
        rect((cols[key]-half_m, y0, cols[key]+half_m, y1), (28, 26, 16))

y = top
text((left, y), "torvalds/linux   \u00b7   97,399 files, 2.1 GB   \u00b7   fang v0.2.3   \u00b7   Dec 23, 2026", inter(22, "SemiBold"), SECTION)
y += sec_h
block_top = y
block_bot = y + head_h + row_h*len(linux)
shade(block_top, block_bot, linux_cols, 86, 70)
draw_header(y, linux_cols, "fang v0.2.3", False)
y += head_h
hline(y)

for i, (lab, rt, ft, sp, rr, fr, rm) in enumerate(linux):
    cy = y + row_h/2
    text((left, cy), lab, mono(17), TEXT, anchor="lm")
    vals = [
        ("rg_t", rt, TEXT, "Medium"),
        ("fg_t", ft, FANG_FG, "SemiBold"),
        ("sp", sp, MULT, "SemiBold"),
        ("rg_m", rr, TEXT, "Medium"),
        ("fg_m", fr, FANG_FG, "SemiBold"),
        ("rm", rm, MULT, "SemiBold"),
    ]
    for key, v, fill, wt in vals:
        text((linux_cols[key], cy), v, inter(18, wt), fill, anchor="mm")
    y += row_h
    if i != len(linux)-1:
        hline(y)

y += gap
text((left, y), "golang/go   \u00b7   16,818 files, 207 MB   \u00b7   fang v0.2.3   \u00b7   Dec 23, 2026", inter(22, "SemiBold"), SECTION)
y += sec_h
block_top = y
block_bot = y + head_h + row_h*len(go)
shade(block_top, block_bot, go_cols, 72, 62)
draw_header(y, go_cols, "fang v0.2.3", True)
y += head_h
hline(y)

for i, row in enumerate(go):
    lab, rt, ft, it, sp, rr, fr, ir, rm = row
    cy = y + row_h/2
    text((left, cy), lab, mono(17), TEXT, anchor="lm")
    vals = [
        ("rg_t", rt, TEXT, "Medium"),
        ("fg_t", ft, FANG_FG, "SemiBold"),
        ("ig_t", it, TEXT if it != "\u2014" else MUTED, "Medium"),
        ("sp", sp, MULT, "SemiBold"),
        ("rg_m", rr, TEXT, "Medium"),
        ("fg_m", fr, FANG_FG, "SemiBold"),
        ("ig_m", ir, TEXT if ir != "\u2014" else MUTED, "Medium"),
        ("rm", rm, MULT, "SemiBold"),
    ]
    for key, v, fill, wt in vals:
        text((go_cols[key], cy), v, inter(18, wt), fill, anchor="mm")
    y += row_h
    if i != len(go)-1:
        hline(y)

y += 26
text((left, y), "instantgrep is only on golang/go, where it finished an index: build 5:24.49, 55 MB on disk, peak resident 2,407,484 KB. fang and ripgrep need no index.", inter(17), MUTED)
y += 28
text((left, y), "instantgrep times are the shipped daemon, which reloaded its index on each query. The dash means that instantgrep query was not timed.", inter(17), MUTED)
y += 28
text((left, y), "binary size: fang v0.2.3 is 2,553,312 bytes. ripgrep 16.0.0 is 5,220,648 bytes.", inter(17), MUTED)

img = img.resize((W, H), Image.Resampling.LANCZOS)
img.save(OUT)
print(OUT, img.size)
for row in go:
    print(" | ".join(row))
for k, v in raw.items():
    print(k, {t: (round(x[0], 4), round(x[1], 4), x[2]) for t, x in v.items()})
