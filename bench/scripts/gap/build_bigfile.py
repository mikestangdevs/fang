#!/usr/bin/env python3
#!/usr/bin/env python3
"""Build corpora/big.txt: reproducible ~700 MB single text file from pinned real corpora.

Usage: python3 build_bigfile.py SRC_DIR OUT_FILE

SRC_DIR must contain:
  sherlock.txt  Project Gutenberg #1661, https://www.gutenberg.org/files/1661/1661-0.txt
                (607,504 bytes, UTF-8 BOM, sha256 b9c105a5c0cf9fcb37c7d0211658851ed56074519c9455d15e20f04c0c5a3174)
  linux/        torvalds/linux at a7074f67f842
  vscode/       microsoft/vscode at efda38e70c05
  go/           golang/go at 203c30e5a71d

Start with sherlock.txt, then append text files (no NUL in first 8 KiB) from
linux/Documentation, vscode, go, linux, each tree walked in sorted order, skipping .git,
until >= TARGET bytes. No truncation.

Expected output: 700,007,646 bytes, 19,320,505 lines,
sha256 de25f7b101297a2f6aab6a2941b8d527f307cb907b5240fc3a376ee6c8c5901b
"""
import os, sys
if len(sys.argv) != 3:
    sys.exit(__doc__)
SRC = sys.argv[1]
OUT = sys.argv[2]
TARGET = 700_000_000
out = bytearray(open(f'{SRC}/sherlock.txt', 'rb').read())
def walk(root):
    for dp, dns, fns in os.walk(root):
        dns.sort(); fns.sort()
        dns[:] = [d for d in dns if d != '.git']
        for f in fns:
            p = os.path.join(dp, f)
            if os.path.islink(p): continue
            yield p
nfiles = 0
for root in ['linux/Documentation', 'vscode', 'go', 'linux']:
    for p in walk(f'{SRC}/{root}'):
        if len(out) >= TARGET: break
        try:
            b = open(p, 'rb').read()
        except Exception:
            continue
        if b'\0' in b[:8192]: continue
        out += b; nfiles += 1
    print(root, len(out), nfiles)
open(OUT, 'wb').write(out)
print('total', len(out), 'files appended', nfiles)
