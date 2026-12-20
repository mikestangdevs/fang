#!/usr/bin/env python3
"""Render bench/results/fang-vs-rg-linux.png from the v0.2.0 hyperfine exports.
Usage: python3 chart.py <json-dir> <out.png>"""
import json, math, statistics, sys
from PIL import Image, ImageDraw, ImageFont

S = 2
BG = (13, 17, 23); PANEL = (22, 27, 34); BORDER = (48, 54, 61); GRID = (33, 38, 45)
TEXT = (230, 237, 243); MUTED = (139, 148, 158)
RG = (110, 122, 138); FANG = (45, 212, 191)
WIN_BG = (13, 60, 58); WIN_FG = (94, 234, 212); WIN_LINE = (20, 110, 100)
LOSE_BG = (60, 30, 30); LOSE_FG = (248, 160, 150); LOSE_LINE = (120, 60, 55)
INTER = "/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

def inter(size, weight="Regular"):
    f = ImageFont.truetype(INTER, size * S)
    try: f.set_variation_by_name(weight)
    except Exception: pass
    return f
def mono(size): return ImageFont.truetype(MONO, size * S)

LABELS = [
 ("01", "PM_RESUME"),
 ("02", "-n PM_RESUME"),
 ("03", "-n -i PM_RESUME"),
 ("04", "--files"),
 ("05", "PM_RESUME|PM_SUSPEND|PM_HIBERNATE|PM_RESTORE"),
 ("06", "16 literals"),
 ("07", "32 literals"),
 ("08", "32 literals -i"),
 ("09", r"\b\w{10,}\b"),
 ("10", r"-P '(?<=EXPORT_SYMBOL\()\w+'"),
 ("11", r"-P '(?<=CONFIG_)[A-Z0-9_]+'"),
 ("12", r"-P '(\w+)\s*==\s*\1'"),
]

def load(jd):
    rows = []
    for cid, lab in LABELS:
        d = json.load(open(f"{jd}/{cid}.json"))
        rg, fg = d["results"]
        a = statistics.median(m["time_wall_clock"]["value"] for m in rg["measurements"]) * 1000
        b = statistics.median(m["time_wall_clock"]["value"] for m in fg["measurements"]) * 1000
        rows.append((lab, a, b))
    return rows

def render(rows, out, log_scale):
    W = 1600
    top = 250; row_h = 66; bar_h = 19; gap = 5
    H = top + row_h * len(rows) + 70
    img = Image.new("RGB", (W * S, H * S), BG); d = ImageDraw.Draw(img)
    def text(xy, s, font, fill, anchor="la"): d.text((xy[0]*S, xy[1]*S), s, font=font, fill=fill, anchor=anchor)
    def rect(box, fill, radius=0, outline=None, width=1):
        b = [v*S for v in box]
        if radius: d.rounded_rectangle(b, radius=radius*S, fill=fill, outline=outline, width=width*S)
        else: d.rectangle(b, fill=fill, outline=outline, width=width*S)

    text((64, 44), "fang v0.2.2 vs ripgrep 16.0.0 on torvalds/linux", inter(40, "Bold"), TEXT)
    text((64, 100), "97,399 files, 2.1 GB  ·  hyperfine 2.0.0 warm-cache medians (3 warmups, 7 runs)  ·  Intel Xeon, 8 vCPU, 15 GiB  ·  Linux 6.12", inter(20, "Medium"), MUTED)
    lx, ly = 64, 150
    rect((lx, ly, lx+22, ly+14), RG, radius=3)
    text((lx+30, ly+7), "ripgrep 16.0.0", inter(18, "Medium"), TEXT, anchor="lm")
    lx2 = lx + 30 + d.textlength("ripgrep 16.0.0", font=inter(18, "Medium"))/S + 28
    rect((lx2, ly, lx2+22, ly+14), FANG, radius=3)
    text((lx2+30, ly+7), "fang v0.2.2", inter(18, "Medium"), TEXT, anchor="lm")
    note = "lower is faster  ·  speedup = rg time / fang time" + ("  ·  log scale" if log_scale else "")
    text((1536, ly+7), note, inter(17), MUTED, anchor="rm")

    PY1 = top + row_h*len(rows) + 30
    rect((40, 196, 1560, PY1), PANEL, radius=14, outline=BORDER, width=1)

    LAB_R = 640; BAR_X = 664; BAR_MAX = 560; BADGE_CX = 1468
    maxv = max(max(a, b) for _, a, b in rows)
    bottom = top + row_h*len(rows) - 12
    f_axis = inter(15)
    if log_scale:
        lo = 10.0
        hi = 10 ** math.ceil(math.log10(maxv))
        def X(v): return BAR_X + (math.log10(v) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) * BAR_MAX
        ticks = [t for t in (10, 100, 1000, 10000) if lo <= t <= hi]
        fmt = lambda t: f"{t:,} ms"
    else:
        hi = math.ceil(maxv / 50.0) * 50
        def X(v): return BAR_X + v / hi * BAR_MAX
        step = 50 if hi <= 400 else 500
        ticks = list(range(0, int(hi)+1, step))
        fmt = lambda t: f"{t} ms"
    for t in ticks:
        x = X(t) if not (log_scale is False and t == 0) else BAR_X
        d.line([(x*S, (top-10)*S), (x*S, bottom*S)], fill=GRID, width=S)
        text((x, bottom + 8), fmt(t), f_axis, MUTED, anchor="ma")

    f_cmd = mono(17); f_val = inter(16, "Medium"); f_badge = inter(18, "Bold")
    for i, (lab, a, b) in enumerate(rows):
        y = top + i*row_h
        text((LAB_R, y + bar_h + gap/2), lab, f_cmd, TEXT, anchor="rm")
        for (v, col, yy, fg) in ((a, RG, y, (176, 186, 197)), (b, FANG, y + bar_h + gap, FANG)):
            x1 = X(v)
            rect((BAR_X, yy, max(x1, BAR_X+3), yy + bar_h), col, radius=4)
            text((x1 + 10, yy + bar_h/2), f"{v:,.2f} ms", f_val, fg, anchor="lm")
        sp = a / b
        win = sp >= 1
        cy = y + bar_h + gap/2; bw, bh = 92, 34
        rect((BADGE_CX-bw/2, cy-bh/2, BADGE_CX+bw/2, cy+bh/2), WIN_BG if win else LOSE_BG, radius=8,
             outline=WIN_LINE if win else LOSE_LINE, width=1)
        text((BADGE_CX, cy), f"{sp:.2f}x", f_badge, WIN_FG if win else LOSE_FG, anchor="mm")
    img.save(out, dpi=(144, 144))
    print(out, img.size)

if __name__ == "__main__":
    jd, out = sys.argv[1], sys.argv[2]
    rows = load(jd)
    render(rows, out, log_scale=("--linear" not in sys.argv))
