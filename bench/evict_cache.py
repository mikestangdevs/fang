#!/usr/bin/env python3
"""Drop files from the OS page cache without root, via posix_fadvise(POSIX_FADV_DONTNEED).

Usage:
  python3 bench/evict_cache.py corpus.txt          # one or more files
  python3 bench/evict_cache.py --tree ./linux      # every regular file under a directory

Used by the cold-cache hyperfine runs as --prepare. Verify it works on your
filesystem by comparing a run right after eviction with a warm run.
"""
import os
import sys


def evict_file(path):
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return 0
    try:
        os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
        return 1
    finally:
        os.close(fd)


def evict_tree(root):
    n = 0
    for dp, dns, fns in os.walk(root):
        for f in fns:
            p = os.path.join(dp, f)
            if os.path.islink(p):
                continue
            n += evict_file(p)
    return n


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    if argv[1] == "--tree":
        for root in argv[2:]:
            n = evict_tree(root)
            print(f"evicted {n} files", file=sys.stderr)
    else:
        for p in argv[1:]:
            evict_file(p)


if __name__ == "__main__":
    main(sys.argv)
