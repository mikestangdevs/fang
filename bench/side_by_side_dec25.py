#!/usr/bin/env python3
"""Speed and peak ram as two tables side by side. fang is the first tool column."""
import json, statistics as st
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

S = 2
BG = (8, 10, 14)
TEXT = (236, 239, 244)
MUTED = (150, 158, 170)
LINE = (38, 43, 52)
FANG_FG = (94, 234, 212)
HEAD = (190, 198, 208)
SECTION = (120, 200, 190)
WIN = (18, 78, 92)
OTHER_WIN = (42, 48, 58)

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

def med_named(path, name):
    j = json.load(open(path))
    r = next(x for x in j["results"] if x.get("name") == name)
    m = r["measurements"]
    t = st.median(x["time_wall_clock"]["value"] for x in m) * 1000
    ram = st.median(x["memory_peak_resident"]["value"] for x in m) / 1048576
    return t, ram

def med_idx(path, idx):
    j = json.load(open(path))
    r = j["results"][idx]
    m = r["measurements"]
    t = st.median(x["time_wall_clock"]["value"] for x in m) * 1000
    ram = st.median(x["memory_peak_resident"]["value"] for x in m) / 1048576
    return t, ram

def ms(v):
    return f"{v:,.2f} ms"

def mib(v):
    return f"{v:,.2f} MiB"

linux_labels = [
    "PM_RESUME",
    "-n PM_RESUME",
    "-n -i PM_RESUME",
    "--files",
    "PM_RESUME|PM_SUSPEND|PM_HIBERNATE|PM_RESTORE",
    "16 literals",
    "32 literals",
    "32 literals -i",
    r"\b\w{10,}\b",
    r"-P '(?<=EXPORT_SYMBOL\()\w+'",
    r"-P '(?<=CONFIG_)[A-Z0-9_]+'",
    r"-P '(\w+)\s*==\s*\1'",
]

linux = []
for i, lab in enumerate(linux_labels, 1):
    p = str(Path(__file__).resolve().parent / "results" / "linux-dec25" / f"{i:02d}.json")
    linux.append((lab, {
        "fang": med_named(p, "fang"),
        "rg": med_named(p, "rg"),
        "bgrep": med_named(p, "bgrep"),
    }))

go = []
for lab, name in [("gogo", "go-rare"), ("runtime", "go-common"), ("-i runtime", "go-ci"), ("gogo|goready|gosched", "go-alt")]:
    p = str(Path(__file__).resolve().parent / "results" / "hyperfine-json-go-v0.2.3" / f"{name}.json")
    n = len(json.load(open(p))["results"])
    cells = {"rg": med_idx(p, 0), "fang": med_idx(p, 1)}
    cells["instantgrep"] = med_idx(p, 2) if n > 2 else (None, None)
    go.append((lab, cells))

W = 2520
# left panel speed, right panel ram
panels = {
    "speed": {"label_x": 40, "cols": [640, 850, 1060], "right": 1180},
    "ram": {"label_x": 1300, "cols": [1900, 2110, 2320], "right": 2480},
}

top = 150
sec_h = 46
head_h = 58
row_h = 62
gap = 42
foot_h = 140
H = top + sec_h + head_h + row_h * len(linux) + gap + sec_h + head_h + row_h * len(go) + foot_h

img = Image.new("RGB", (W * S, H * S), BG)
d = ImageDraw.Draw(img)

def text(xy, s, font, fill, anchor="la"):
    d.text((xy[0] * S, xy[1] * S), s, font=font, fill=fill, anchor=anchor)

def rect(box, fill):
    d.rectangle([v * S for v in box], fill=fill)

def hline(y, x0, x1):
    d.line([(x0 * S, y * S), (x1 * S, y * S)], fill=LINE, width=S)

text((40, 32), "fang  ·  speed and memory", inter(40, "Bold"), TEXT)
text((40, 88), "speed and peak ram are side by side  ·  the highlighted cell is the best in that row  ·  lower is better", inter(20, "Medium"), MUTED)

def header(y, panel, names):
    p = panels[panel]
    text((p["label_x"], y + 30), "workload", inter(16, "Medium"), MUTED, anchor="lm")
    for x, name, is_fang in zip(p["cols"], names, [True, False, False]):
        text((x, y + 30), name, inter(18, "SemiBold"), FANG_FG if is_fang else HEAD, anchor="mm")

def draw_block(y, rows, keys, names, metric):
    # metric 0 time, 1 ram
    for panel in ("speed", "ram"):
        p = panels[panel]
        hline(y, p["label_x"], p["right"])
    idx = 0 if metric == "speed" else 1
    fmt = ms if metric == "speed" else mib
    yy = y
    for i, (lab, cells) in enumerate(rows):
        y0, y1 = yy, yy + row_h
        cy = yy + row_h / 2
        present = [(k, cells[k][idx]) for k in keys if cells[k][idx] is not None]
        winner = min(present, key=lambda kv: kv[1])[0]
        for panel, use_idx, use_fmt in (("speed", 0, ms), ("ram", 1, mib)):
            p = panels[panel]
            present = [(k, cells[k][use_idx]) for k in keys if cells[k][use_idx] is not None]
            winner = min(present, key=lambda kv: kv[1])[0]
            text((p["label_x"], cy), lab, mono(16), TEXT, anchor="lm")
            for x, k in zip(p["cols"], keys):
                val = cells[k][use_idx]
                if val is None:
                    text((x, cy), "—", inter(18, "Medium"), MUTED, anchor="mm")
                    continue
                if k == winner:
                    rect((x - 92, y0 + 7, x + 92, y1 - 7), WIN if k == "fang" else OTHER_WIN)
                fill = FANG_FG if k == "fang" else TEXT
                text((x, cy), use_fmt(val), inter(18, "SemiBold" if k == "fang" else "Medium"), fill, anchor="mm")
        yy += row_h
        if i != len(rows) - 1:
            for panel in ("speed", "ram"):
                p = panels[panel]
                hline(yy, p["label_x"], p["right"])
    return yy

y = top
text((panels["speed"]["label_x"], y), "torvalds/linux  ·  speed", inter(22, "SemiBold"), SECTION)
text((panels["ram"]["label_x"], y), "torvalds/linux  ·  peak ram", inter(22, "SemiBold"), SECTION)
y += sec_h
text((panels["speed"]["label_x"], y - 8), "97,399 files, 2.1 GB  ·  fang v0.2.3", inter(15), MUTED)
text((panels["ram"]["label_x"], y - 8), "97,399 files, 2.1 GB  ·  fang v0.2.3", inter(15), MUTED)
header(y, "speed", ["fang v0.2.3", "ripgrep 16.0.0", "bgrep 0.1.9"])
header(y, "ram", ["fang v0.2.3", "ripgrep 16.0.0", "bgrep 0.1.9"])
y += head_h
y = draw_block(y, linux, ["fang", "rg", "bgrep"], None, "speed")

y += gap
text((panels["speed"]["label_x"], y), "golang/go  ·  speed", inter(22, "SemiBold"), SECTION)
text((panels["ram"]["label_x"], y), "golang/go  ·  peak ram", inter(22, "SemiBold"), SECTION)
y += sec_h
text((panels["speed"]["label_x"], y - 8), "16,818 files, 207 MB  ·  fang v0.2.3  ·  Dec 23, 2026", inter(15), MUTED)
text((panels["ram"]["label_x"], y - 8), "16,818 files, 207 MB  ·  fang v0.2.3  ·  Dec 23, 2026", inter(15), MUTED)
header(y, "speed", ["fang v0.2.3", "ripgrep 16.0.0", "instantgrep v0.0.7"])
header(y, "ram", ["fang v0.2.3", "ripgrep 16.0.0", "instantgrep v0.0.7"])
y += head_h
y = draw_block(y, go, ["fang", "rg", "instantgrep"], None, "speed")

y += 28
text((40, y), "instantgrep is only on golang/go, where it finished an index: build 5:24.49, 55 MB on disk, peak resident 2,407,484 KB. fang and ripgrep need no index.", inter(17), MUTED)
y += 28
text((40, y), "instantgrep times are the shipped daemon, which reloaded its index on each query. The dash means that instantgrep query was not timed.", inter(17), MUTED)
y += 28
text((40, y), "binary size: fang v0.2.3 is 2,553,312 bytes. ripgrep 16.0.0 is 5,220,648 bytes. bgrep 0.1.9 is 4,451,248 bytes.", inter(17), MUTED)

out = str(Path(__file__).resolve().parent / "results" / "fang-speed-ram-table-v0.2.3.png")
img = img.resize((W, H), Image.Resampling.LANCZOS)
img.save(out)
print(out, img.size)
