#!/usr/bin/env python3
"""Print median wall time and peak ram from the Dec 25 bgrep hyperfine logs."""
import json
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "results"

def med_named(path, name):
    j = json.load(open(path))
    r = next(x for x in j["results"] if x.get("name") == name)
    m = r["measurements"]
    t = st.median(x["time_wall_clock"]["value"] for x in m) * 1000
    ram = st.median(x["memory_peak_resident"]["value"] for x in m) / 1048576
    exits = sorted({x.get("exit_code") for x in m})
    return t, ram, exits

def show(title, files):
    print(title)
    print(f"{'file':<16} {'tool':<8} {'median ms':>12} {'peak MiB':>12} exits")
    for label, path in files:
        for name in ("fang", "rg", "bgrep"):
            t, ram, exits = med_named(path, name)
            print(f"{label:<16} {name:<8} {t:12.2f} {ram:12.2f} {exits}")

linux = [(f"{i:02d}", ROOT / "linux-dec25" / f"{i:02d}.json") for i in range(1, 13)]
show("linux-dec25", linux)
go = [(n, ROOT / "go-bgrep-dec25" / f"{n}.json") for n in ("go-rare", "go-common", "go-ci", "go-alt")]
show("go-bgrep-dec25", go)
