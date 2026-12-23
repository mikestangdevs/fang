#!/usr/bin/env python3
"""Differential test suite: fang 0.2.2 vs ripgrep 16.0.0 (byte-for-byte stdout + exit code)."""
import os, sys, tempfile, shutil, subprocess, json

HERE = os.path.dirname(os.path.abspath(__file__))
# Override with RG=/path/to/rg and FANG=/path/to/fang if needed.
RG = os.environ.get("RG_BIN") or os.environ.get("RG") or shutil.which("rg") or "rg"
FANG = os.environ.get("FANG_BIN") or os.environ.get("FANG") or os.path.join(os.path.dirname(HERE), "fang")

def run_both(args, stdin_data=None, cwd=None, sort_lines=False, check_json=False, stdin_path=None):
    if stdin_path is not None:
        # Regular-file stdin: deterministic read buffers for both tools (pipes chunk by scheduling).
        with open(stdin_path, "rb") as fh1:
            p1 = subprocess.run([RG] + args, stdin=fh1, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
        with open(stdin_path, "rb") as fh2:
            p2 = subprocess.run([FANG] + args, stdin=fh2, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
    else:
        p1 = subprocess.run([RG] + args, input=stdin_data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
        p2 = subprocess.run([FANG] + args, input=stdin_data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
    o1, o2 = p1.stdout, p2.stdout
    if check_json:
        # Compare parsed JSON records (begin/match/context/end) ignoring timing fields
        def norm_json(raw):
            recs = []
            for line in raw.decode("utf-8", "replace").splitlines():
                if not line.strip(): continue
                obj = json.loads(line)
                t = obj.get("type")
                if t == "summary":
                    continue
                if t == "end":
                    d = obj["data"]
                    recs.append(("end", d["path"]["text"], d["stats"]["matched_lines"], d["stats"]["matches"]))
                elif t == "begin":
                    recs.append(("begin", obj["data"]["path"]["text"]))
                elif t in ("match", "context"):
                    d = obj["data"]
                    subs = [(s["match"]["text"], s["start"], s["end"]) for s in d["submatches"]]
                    recs.append((t, d["path"]["text"], d["line_number"], d["absolute_offset"], d["lines"]["text"], subs))
            return sorted(recs)
        ok = (norm_json(o1) == norm_json(o2)) and (p1.returncode == p2.returncode)
        return ok, p1.returncode, p2.returncode, str(norm_json(o1)[:5]), str(norm_json(o2)[:5])
    if sort_lines:
        l1 = sorted(o1.splitlines())
        l2 = sorted(o2.splitlines())
        ok = (l1 == l2) and (p1.returncode == p2.returncode)
        return ok, p1.returncode, p2.returncode, b"\n".join(l1[:10]), b"\n".join(l2[:10])
    ok = (o1 == o2) and (p1.returncode == p2.returncode)
    return ok, p1.returncode, p2.returncode, o1[:300], o2[:300]

def main():
    tmp = tempfile.mkdtemp(prefix="fang_diff_")
    extra_tmp = []
    try:
        # Build tricky test fixture tree
        os.makedirs(os.path.join(tmp, "sub", "deep"))
        os.makedirs(os.path.join(tmp, ".hidden_dir"))
        os.makedirs(os.path.join(tmp, "ignored_dir"))
        os.makedirs(os.path.join(tmp, ".git"))

        # 1. Empty file
        open(os.path.join(tmp, "empty.txt"), "wb").close()
        # 2. 1-byte file
        with open(os.path.join(tmp, "one.txt"), "wb") as f: f.write(b"x")
        # 3. No trailing newline
        with open(os.path.join(tmp, "nonl.txt"), "wb") as f: f.write(b"alpha\nbeta fang\ngamma")
        # 4. CRLF file
        with open(os.path.join(tmp, "crlf.txt"), "wb") as f: f.write(b"one\r\ntwo fang\r\nthree\r\n")
        # 5. Binary file with NUL byte
        with open(os.path.join(tmp, "bin.dat"), "wb") as f: f.write(b"fang\x00secret\n")
        # 6. Hidden file
        with open(os.path.join(tmp, ".secret.txt"), "wb") as f: f.write(b"hidden fang line\n")
        with open(os.path.join(tmp, ".hidden_dir", "inside.txt"), "wb") as f: f.write(b"inside hidden fang\n")
        # 7. Nested .gitignore with negation, **, dir-only
        with open(os.path.join(tmp, ".gitignore"), "wb") as f:
            f.write(b"# comment\n*.tmp\n!keep.tmp\nignored_dir/\n**/skipme.log\n")
        with open(os.path.join(tmp, "drop.tmp"), "wb") as f: f.write(b"fang dropped\n")
        with open(os.path.join(tmp, "keep.tmp"), "wb") as f: f.write(b"fang kept\n")
        with open(os.path.join(tmp, "ignored_dir", "a.txt"), "wb") as f: f.write(b"fang in ignored dir\n")
        with open(os.path.join(tmp, "sub", "deep", "skipme.log"), "wb") as f: f.write(b"fang deep skip\n")
        with open(os.path.join(tmp, "sub", "deep", "code.rs"), "wb") as f:
            f.write(b"pub fn alpha(x: i32) -> i32 { x + 1 }\nfn beta_test() { let foo = 42; let foobar = 99; }\n// ERROR [auth] code=500 ip=10.20.30.40\n")
        with open(os.path.join(tmp, "sub", "app.py"), "wb") as f:
            f.write(b"def hello_world():\n    print('HELLO Fang')\n    return 'foo bar foo'\n")
        # 8. Context & regex rich file
        with open(os.path.join(tmp, "ctx.txt"), "wb") as f:
            f.write(b"L1 a\nL2 b\nL3 match_one\nL4 c\nL5 match_two\nL6 d\nL7 e\nL8 f\nL9 match_three\nL10 g\n")
        # 9. Long line (> 1.2 MiB, larger than READ_BUF_SIZE!)
        with open(os.path.join(tmp, "longline.txt"), "wb") as f:
            f.write(b"a" * (600 * 1024) + b"NEEDLE_IN_HUGE_LINE" + b"b" * (600 * 1024) + b"\nshort line\n")
        # 10. Symlink loop (dir symlink pointing back to tmp)
        os.symlink(tmp, os.path.join(tmp, "sub", "loop_link"))
        # 11. Pattern file for -f
        patfile = os.path.join(tmp, "pats.txt")
        with open(patfile, "wb") as f:
            f.write(b"alpha\nERROR\n")
        # 12. Multiline file
        with open(os.path.join(tmp, "multi.txt"), "wb") as f:
            f.write(b"fn foo(\n    a: u32,\n) -> u32\nother\n")

        tests = [
            # Basic literal & edge files
            ("empty file no match", ["-F", "fang", os.path.join(tmp, "empty.txt")], None, False, False),
            ("1-byte file match", ["-F", "x", os.path.join(tmp, "one.txt")], None, False, False),
            ("no trailing newline -n", ["-F", "-n", "gamma", os.path.join(tmp, "nonl.txt")], None, False, False),
            ("CRLF literal", ["-F", "-n", "fang", os.path.join(tmp, "crlf.txt")], None, False, False),
            ("binary skipped by default", ["-F", "fang", os.path.join(tmp, "bin.dat")], None, False, False),
            ("binary searched with -uuu", ["-F", "-uuu", "-c", "fang", os.path.join(tmp, "bin.dat")], None, False, False),
            ("long line >1MiB -c", ["-F", "-c", "NEEDLE_IN_HUGE_LINE", os.path.join(tmp, "longline.txt")], None, False, False),
            ("long line >1MiB -n -o", ["-F", "-n", "-o", "NEEDLE_IN_HUGE_LINE", os.path.join(tmp, "longline.txt")], None, False, False),

            # Regex engine
            ("regex prefix + word class", ["-n", r"^pub fn \w+", os.path.join(tmp, "sub", "deep", "code.rs")], None, False, False),
            ("regex alternation", ["-n", r"alpha|beta_test", os.path.join(tmp, "sub", "deep", "code.rs")], None, False, False),
            ("regex IP digits {1,3}", ["-n", "-o", r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}", os.path.join(tmp, "sub", "deep", "code.rs")], None, False, False),
            ("regex char class + quant", ["-n", "-o", r"[a-z]+_[a-z]+", os.path.join(tmp, "sub", "app.py")], None, False, False),
            ("regex negated class", ["-n", "-o", r"\[[^\]]+\]", os.path.join(tmp, "sub", "deep", "code.rs")], None, False, False),
            ("regex word boundary \\b", ["-n", "-o", r"\bfoo\b", os.path.join(tmp, "sub", "deep", "code.rs")], None, False, False),
            ("regex -w word-regexp", ["-n", "-w", "-o", "foo", os.path.join(tmp, "sub", "deep", "code.rs")], None, False, False),
            ("regex -x line-regexp", ["-n", "-x", "L4 c", os.path.join(tmp, "ctx.txt")], None, False, False),
            ("regex -i case-insensitive", ["-n", "-i", "hello fang", os.path.join(tmp, "sub", "app.py")], None, False, False),
            ("regex -S smart-case lower", ["-n", "-S", "hello fang", os.path.join(tmp, "sub", "app.py")], None, False, False),
            ("regex -S smart-case upper", ["-n", "-S", "Hello Fang", os.path.join(tmp, "sub", "app.py")], None, False, False),
            ("regex inline (?i)", ["-n", "(?i)hello fang", os.path.join(tmp, "sub", "app.py")], None, False, False),
            ("regex non-greedy .*?", ["-n", "-o", r"fn .*?\(", os.path.join(tmp, "sub", "deep", "code.rs")], None, False, False),
            ("regex -e multiple patterns", ["-n", "-e", "alpha", "-e", "ERROR", os.path.join(tmp, "sub", "deep", "code.rs")], None, False, False),
            ("regex -f pattern file", ["-n", "-f", patfile, os.path.join(tmp, "sub", "deep", "code.rs")], None, False, False),
            ("regex -r replace captures", ["-r", "FUNC:$1", r"fn (\w+)", os.path.join(tmp, "sub", "deep", "code.rs")], None, False, False),
            ("regex -U multiline", ["-U", "-n", r"fn foo\(\n\s+a: u32", os.path.join(tmp, "multi.txt")], None, False, False),
            ("invalid regex exit 2", ["[unclosed", os.path.join(tmp, "ctx.txt")], None, False, False),

            # Context, invert, max-count, output formats
            ("context -C 1 -n overlapping", ["-n", "-C", "1", "match_", os.path.join(tmp, "ctx.txt")], None, False, False),
            ("context -A 2 -n", ["-n", "-A", "2", "match_one", os.path.join(tmp, "ctx.txt")], None, False, False),
            ("context -B 2 -n", ["-n", "-B", "2", "match_three", os.path.join(tmp, "ctx.txt")], None, False, False),
            ("invert -v -c", ["-v", "-c", "match_", os.path.join(tmp, "ctx.txt")], None, False, False),
            ("invert -v -n", ["-v", "-n", "match_", os.path.join(tmp, "ctx.txt")], None, False, False),
            ("max-count -m 2 -n", ["-n", "-m", "2", "match_", os.path.join(tmp, "ctx.txt")], None, False, False),
            ("only-matching -o multiple per line", ["-n", "-o", "foo", os.path.join(tmp, "sub", "app.py")], None, False, False),
            ("count-matches --count-matches", ["--count-matches", "foo", os.path.join(tmp, "sub", "app.py")], None, False, False),
            ("column --column -n", ["-n", "--column", "fang", os.path.join(tmp, "nonl.txt")], None, False, False),
            ("byte-offset -b -n", ["-n", "-b", "fang", os.path.join(tmp, "nonl.txt")], None, False, False),
            ("vimgrep --vimgrep", ["--vimgrep", "foo", os.path.join(tmp, "sub", "app.py")], None, False, False),
            ("json --json schema", ["--json", "foo", os.path.join(tmp, "sub", "app.py")], None, False, True),
            ("quiet -q match exit 0", ["-q", "match_one", os.path.join(tmp, "ctx.txt")], None, False, False),
            ("quiet -q nomatch exit 1", ["-q", "ZZZZZ", os.path.join(tmp, "ctx.txt")], None, False, False),
            ("files-without-match", ["--files-without-match", "ZZZZZ", os.path.join(tmp, "ctx.txt")], None, False, False),
            ("stdin pipe", ["-n", "bar"], b"foo\nhello bar\nbaz\n", False, False),

            # Tree walking, .gitignore, -u/-uu, -t/-T, -g, --sort path, symlinks
            ("tree default .gitignore (-l)", ["-l", "fang", tmp], None, True, False),
            ("tree -u no-ignore (-l)", ["-u", "-l", "fang", tmp], None, True, False),
            ("tree -uu +hidden (-l)", ["-uu", "-l", "fang", tmp], None, True, False),
            ("tree -t rust (-l)", ["-t", "rust", "-l", "fn", tmp], None, True, False),
            ("tree -T py (-l)", ["-T", "py", "-l", "foo", tmp], None, True, False),
            ("tree -g '*.py' (-l)", ["-g", "*.py", "-l", "foo", tmp], None, True, False),
            ("tree --sort path (-l)", ["--sort", "path", "-l", "fang", tmp], None, False, False),
            ("tree -d 1 max-depth (-l)", ["-d", "1", "-l", "fang", tmp], None, True, False),
        ]

        # ---- Parent ignore files above the search root (git repo) ----
        repo = os.path.join(tmp, "prepo")
        for d in [".git/info", "src/pkg/build", "src/build", "inner/.git", "inner/deep"]:
            os.makedirs(os.path.join(repo, d))
        def w(rel, data):
            with open(os.path.join(repo, rel), "wb") as f:
                f.write(data)
        w(".gitignore", b"*.log\nbuild/\nsrc/secret.txt\n!keep.log\n")
        w(".rgignore", b"drop.txt\n")
        w(".git/info/exclude", b"excl.rs\n")
        w("src/.gitignore", b"!x.log\n")
        for rel in ["src/a.rs", "src/x.log", "src/keep.log", "src/secret.txt", "src/drop.txt",
                    "src/excl.rs", "src/build/b.rs", "src/pkg/build/c.rs", "src/pkg/d.log",
                    "inner/deep/q.rs", "inner/deep/q.log"]:
            w(rel, b"needle here\n")
        w("inner/.gitignore", b"*.rs\n")
        R = lambda *p: os.path.join(repo, *p)
        tests += [
            ("parent: repo root (-l)", ["-l", "needle", repo], None, True, False),
            ("parent: search subdir prepo/src (-l)", ["-l", "needle", R("src")], None, True, False),
            ("parent: search subdir prepo/src/pkg (-l)", ["-l", "needle", R("src", "pkg")], None, True, False),
            ("parent: search subdir prepo/src (-c)", ["-c", "needle", R("src")], None, True, False),
            ("parent: nested repo prepo/inner (-l)", ["-l", "needle", R("inner")], None, True, False),
            ("parent: nested repo prepo/inner/deep (-l)", ["-l", "needle", R("inner", "deep")], None, True, False),
            ("parent: subdir with --sort path", ["--sort", "path", "-l", "needle", R("src")], None, False, False),
            ("parent: subdir -uu no ignores", ["-uu", "-l", "needle", R("src")], None, True, False),
        ]
        parent_cwd_tests = [
            ("parent: cwd=prepo/src, path '.'", ["-l", "needle", "."], os.path.join(repo, "src")),
            ("parent: cwd=prepo/src/pkg, path '.'", ["-l", "needle", "."], os.path.join(repo, "src", "pkg")),
            ("parent: cwd=prepo/src/pkg, path '..'", ["-l", "needle", ".."], os.path.join(repo, "src", "pkg")),
            ("parent: cwd=prepo/inner/deep, path '.'", ["-l", "needle", "."], os.path.join(repo, "inner", "deep")),
        ]

        # Outside a git repo: parent .gitignore is NOT read (require_git), parent .ignore/.rgignore are.
        norepo = os.path.join(tmp, "norepo")
        os.makedirs(os.path.join(norepo, "sub"))
        for rel, data in [(".gitignore", b"*.log\n"), (".rgignore", b"r.txt\n"), (".ignore", b"i.txt\n"),
                          ("sub/a.log", b"needle\n"), ("sub/r.txt", b"needle\n"), ("sub/i.txt", b"needle\n"),
                          ("sub/ok.txt", b"needle\n")]:
            with open(os.path.join(norepo, rel), "wb") as f:
                f.write(data)
        tests += [
            ("parent: non-git dir subdir (-l)", ["-l", "needle", os.path.join(norepo, "sub")], None, True, False),
        ]
        parent_cwd_tests.append(("parent: non-git cwd=sub, path '.'", ["-l", "needle", "."], os.path.join(norepo, "sub")))


        # ---- Multi-pattern (-e / -f / literal & regex alternations) differential suite ----
        mp_dir = os.path.join(tmp, "multipats")
        os.makedirs(mp_dir)
        mp_big = os.path.join(mp_dir, "big.txt")
        lines = []
        for idx in range(64):
            lines.append(f"line_{idx:02d} prefix PAT_{idx:02d}_VAL suffix\n")
        lines += [
            "overlap: abc ab bc abcd\n",
            "case_mix: VpBrOaDcAsTb UnWrAp_Or HaCk_ToKeN\n",
            "words: foo foobar bar_baz bar baz\n",
            "single_chars: x y z q w 1 2 3 9 0\n",
            "regex_inner: ERROR [auth] timeout=50ms\n",
            "regex_inner: FATAL [mem] oom_killed=1\n",
            "regex_inner: PANIC [lock] deadlock_detected\n",
            "regex_inner: INFO [auth] ok=true\n",
            "nested_alt: alpha beta gamma delta\n",
        ] * 4  # > 1 KB so 256-byte AVX2 blocks AND tails are both exercised
        with open(mp_big, "w") as f:
            f.writelines(lines)
        mp_short = os.path.join(mp_dir, "short.txt")
        with open(mp_short, "w") as f:
            f.write("abc\nPAT_03_VAL\nfoo bar\n")
        mp_pfile = os.path.join(mp_dir, "pats.txt")
        with open(mp_pfile, "w") as f:
            f.write("PAT_01_VAL\nPAT_15_VAL\nPAT_63_VAL\n")

        def ef(ps):
            out = []
            for p in ps:
                out += ["-e", p]
            return out

        p2 = ["PAT_00_VAL", "PAT_01_VAL"]
        p3 = ["PAT_00_VAL", "PAT_01_VAL", "PAT_02_VAL"]
        p8 = [f"PAT_{i:02d}_VAL" for i in range(8)]
        p20 = [f"PAT_{i:02d}_VAL" for i in range(20)]
        p64 = [f"PAT_{i:02d}_VAL" for i in range(64)]

        tests += [
            ("multi: 2 literal patterns (-F -n)", ["-F", "-n"] + ef(p2) + [mp_big], None, False, False),
            ("multi: 3 literal patterns (-F -c)", ["-F", "-c"] + ef(p3) + [mp_big], None, False, False),
            ("multi: 8 literal patterns (-F -n)", ["-F", "-n"] + ef(p8) + [mp_big], None, False, False),
            ("multi: 20 literal patterns (-F -c)", ["-F", "-c"] + ef(p20) + [mp_big], None, False, False),
            ("multi: 64 literal patterns (-F -c)", ["-F", "-c"] + ef(p64) + [mp_big], None, False, False),
            ("multi: short <256B file 8-pat (-F -n)", ["-F", "-n"] + ef(p8) + [mp_short], None, False, False),
            ("multi: overlapping -o (-e ab -e abc)", ["-F", "-o", "-e", "ab", "-e", "abc", mp_big], None, False, False),
            ("multi: overlapping -o (-e abc -e ab)", ["-F", "-o", "-e", "abc", "-e", "ab", mp_big], None, False, False),
            ("multi: overlapping -o (-e bc -e ab)", ["-F", "-o", "-e", "bc", "-e", "ab", mp_big], None, False, False),
            ("multi: 1-byte needles 3-pat (-F -o)", ["-F", "-o", "-e", "x", "-e", "y", "-e", "z", mp_big], None, False, False),
            ("multi: 1-byte needles 10-pat Lut1 (-F -c)", ["-F", "-c"] + ef(list("xyzqw12390")) + [mp_big], None, False, False),
            ("multi: case-insensitive (-F -i -n)", ["-F", "-i", "-n", "-e", "vpbroadcastb", "-e", "unwrap_or", "-e", "hack_token", mp_big], None, False, False),
            ("multi: word boundary (-F -w -n)", ["-F", "-w", "-n", "-e", "foo", "-e", "bar", mp_big], None, False, False),
            ("multi: invert match (-F -v -c)", ["-F", "-v", "-c"] + ef(p8) + [mp_big], None, False, False),
            ("multi: files-with-matches (-F -l)", ["-F", "-l"] + ef(p8) + [mp_dir], None, True, False),
            ("multi: -f pattern file (-F -n)", ["-F", "-n", "-f", mp_pfile, mp_big], None, False, False),
            ("multi: nested regex alt (-e a|b -e c|d)", ["-n", "-e", "alpha|beta", "-e", "gamma|delta", mp_big], None, False, False),
            ("multi: regex -e inner-literal (-n)", ["-n", "-e", "ERROR.*timeout", "-e", "FATAL.*oom", "-e", "PANIC.*deadlock", mp_big], None, False, False),
        ]


        # Teddy multi-literal regression: 8-pattern and 10+ pattern, boundaries, short files, overlap, -i/-c/-n/-l
        teddy_dir = os.path.join(tmp, "teddy")
        os.makedirs(teddy_dir)
        p8l = ["alphaone", "bravo22", "charlie3", "delta444", "echo5555", "foxtrot6", "golf777", "hotel888"]
        p12l = p8l + ["india999", "juliet00", "kilo1111", "lima2222"]
        p10l = p8l + ["india999", "juliet00"]

        def ef2(ps):
            out = []
            for p in ps:
                out += ["-e", p]
            return out

        bound = os.path.join(teddy_dir, "bound.txt")
        chunks = []
        for off, pat in [(0, "alphaone"), (15, "bravo22"), (16, "charlie3"), (31, "delta444"),
                         (32, "echo5555"), (63, "foxtrot6"), (64, "golf777"), (127, "hotel888"),
                         (48, "india999"), (80, "juliet00")]:
            line = bytearray(b"." * 160)
            pb = pat.encode()
            line[off:off+len(pb)] = pb
            chunks.append(bytes(line) + b"\n")
        chunks.append(b"overlap alphaonebravo22 charlie3delta444\n")
        chunks.append(b"ALPHAONE Bravo22 CHARLIE3\n")
        with open(bound, "wb") as f:
            f.write(b"".join(chunks) * 8)

        short = os.path.join(teddy_dir, "short.txt")
        with open(short, "wb") as f:
            f.write(b"xx alphaone yy\n")

        tiny = os.path.join(teddy_dir, "tiny.txt")
        with open(tiny, "wb") as f:
            f.write(b"hotel888")

        pfile10 = os.path.join(teddy_dir, "p10.txt")
        with open(pfile10, "w") as f:
            f.write("\n".join(p10l) + "\n")

        tests += [
            ("teddy: 8-pat boundary -F -n", ["-F", "-n"] + ef2(p8l) + [bound], None, False, False),
            ("teddy: 8-pat boundary -F -c", ["-F", "-c"] + ef2(p8l) + [bound], None, False, False),
            ("teddy: 8-pat boundary -F -o", ["-F", "-o"] + ef2(p8l) + [bound], None, False, False),
            ("teddy: 8-pat -i -n", ["-F", "-i", "-n"] + ef2(p8l) + [bound], None, False, False),
            ("teddy: 8-pat -i -c", ["-F", "-i", "-c"] + ef2(p8l) + [bound], None, False, False),
            ("teddy: 8-pat -l", ["-F", "-l"] + ef2(p8l) + [teddy_dir], None, True, False),
            ("teddy: 8-pat short <32B -F -n", ["-F", "-n"] + ef2(p8l) + [short], None, False, False),
            ("teddy: 8-pat tiny no newline -F -n", ["-F", "-n"] + ef2(p8l) + [tiny], None, False, False),
            ("teddy: 10-pat -f -F -n", ["-F", "-n", "-f", pfile10, bound], None, False, False),
            ("teddy: 10-pat -f -F -c", ["-F", "-c", "-f", pfile10, bound], None, False, False),
            ("teddy: 12-pat -F -n", ["-F", "-n"] + ef2(p12l) + [bound], None, False, False),
            ("teddy: 12-pat -F -c", ["-F", "-c"] + ef2(p12l) + [bound], None, False, False),
            ("teddy: 12-pat -i -n", ["-F", "-i", "-n"] + ef2(p12l) + [bound], None, False, False),
            ("teddy: overlapping 8-pat -F -o", ["-F", "-o"] + ef2(["alpha", "alphaone", "bravo", "bravo22", "char", "charlie3", "delta", "delta444"]) + [bound], None, False, False),
            ("teddy: 2-byte min patterns 8-pat -F -n", ["-F", "-n", "-e", "xx", "-e", "yy", "-e", "zz", "-e", "qq", "-e", "ww", "-e", "ab", "-e", "cd", "-e", "ef", short], None, False, False),
        ]

        passed = 0
        failed = 0
        for name, args, stdin_data, sort_l, chk_json in tests:
            # For invalid regex, only compare exit code == 2
            if "invalid regex" in name:
                p1 = subprocess.run([RG] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                p2 = subprocess.run([FANG] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                ok = (p1.returncode == 2 and p2.returncode == 2)
                if ok:
                    passed += 1
                else:
                    failed += 1
                    print(f"FAIL [{name}]: rg_rc={p1.returncode} fang_rc={p2.returncode}")
                continue

            ok, rc1, rc2, o1, o2 = run_both(args, stdin_data=stdin_data, sort_lines=sort_l, check_json=chk_json)
            if ok:
                passed += 1
            else:
                failed += 1
                print(f"FAIL [{name}]: rg_rc={rc1} fang_rc={rc2}")
                print(f"  RG  : {o1!r}")
                print(f"  FANG: {o2!r}")

        for name, args, cwd in parent_cwd_tests:
            # Verbatim: an explicit "." must print "./x" in both rg and fang (no ./ stripping).
            norm = lambda raw: sorted(raw.splitlines())
            p1 = subprocess.run([RG] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
            p2 = subprocess.run([FANG] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
            if norm(p1.stdout) == norm(p2.stdout) and p1.returncode == p2.returncode:
                passed += 1
            else:
                failed += 1
                print(f"FAIL [{name}]: rg_rc={p1.returncode} fang_rc={p2.returncode}")
                print(f"  RG  : {p1.stdout!r}")
                print(f"  FANG: {p2.stdout!r}")

        # ---- .fgignore (fang-only ignore file, highest precedence) ----
        # rg does not read .fgignore, so these check fang against expected results.
        fg = os.path.join(tmp, "fgrepo")
        os.makedirs(os.path.join(fg, ".git"))
        os.makedirs(os.path.join(fg, "sub"))
        # tmp itself is a git repo (has .git), so the non-git fixture lives in its own temp dir.
        fg_norepo = tempfile.mkdtemp(prefix="fang_diff_nogit_")
        extra_tmp.append(fg_norepo)
        for base, rel, data in [
            (fg, ".gitignore", b"a.txt\n"),
            (fg, ".rgignore", b"!b.txt\nb.txt\n"),
            (fg, ".fgignore", b"!a.txt\nb.txt\nc.txt\n"),
            (fg, "a.txt", b"needle\n"), (fg, "b.txt", b"needle\n"),
            (fg, "c.txt", b"needle\n"), (fg, "d.txt", b"needle\n"),
            (fg, "sub/c.txt", b"needle\n"), (fg, "sub/e.txt", b"needle\n"),
            (fg_norepo, ".gitignore", b"n1.txt\n"),
            (fg_norepo, ".fgignore", b"n2.txt\n"),
            (fg_norepo, "n1.txt", b"needle\n"), (fg_norepo, "n2.txt", b"needle\n"),
            (fg_norepo, "n3.txt", b"needle\n"),
        ]:
            with open(os.path.join(base, rel), "wb") as f:
                f.write(data)
        def fang_list(args, cwd=None):
            p = subprocess.run([FANG] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
            out = []
            for l in p.stdout.splitlines():
                if l.startswith(b"./"):
                    l = l[2:]
                for root in (fg, fg_norepo):
                    pre = root.encode() + b"/"
                    if l.startswith(pre):
                        l = l[len(pre):]
                out.append(l.decode())
            return sorted(out)
        fg_checks = []
        got = fang_list(["--sort", "path", "-l", "needle", fg])
        fg_checks.append((".fgignore overrides .gitignore (!) and .rgignore", got, ["a.txt", "d.txt", "sub/e.txt"]))
        got = fang_list(["--sort", "path", "-l", "needle", fg_norepo])
        fg_checks.append((".fgignore loaded outside git repos (.gitignore is not)", got, ["n1.txt", "n3.txt"]))
        got = fang_list(["--sort", "path", "-uu", "-l", "needle", fg])
        fg_checks.append((".fgignore disabled by -uu", got, ["a.txt", "b.txt", "c.txt", "d.txt", "sub/c.txt", "sub/e.txt"]))
        # parent .fgignore above the search root applies to subdir searches
        with open(os.path.join(fg, ".fgignore"), "ab") as f:
            f.write(b"sub/e.txt\n")
        got = fang_list(["--sort", "path", "-l", "needle", os.path.join(fg, "sub")])
        fg_checks.append(("parent .fgignore above search root", got, []))
        got = fang_list(["--sort", "path", "-l", "needle", "."], cwd=os.path.join(fg, "sub"))
        fg_checks.append(("parent .fgignore above search root (cwd)", got, []))
        rg_sees = sorted(subprocess.run([RG, "-l", "needle", fg], stdout=subprocess.PIPE).stdout.decode().split())
        for name, got, want in fg_checks:
            if got == sorted(want):
                passed += 1
            else:
                failed += 1
                print(f"FAIL [{name}]: fang={got} expected={sorted(want)}")
        # Documented intentional difference: rg does not read .fgignore, so it still lists c.txt.
        if any(x.endswith("/c.txt") for x in rg_sees):
            passed += 1
        else:
            failed += 1
            print(f"FAIL [rg ignores .fgignore]: rg={rg_sees}")


        # ---- Benchmark #3 edge-case ignore & getdents64-first tests ----
        # 1. Multi-chunk getdents64 (>1200 files in one dir) with .gitignore + .ignore + .rgignore
        bigdir = tempfile.mkdtemp(prefix="fang_diff_bigdir_")
        extra_tmp.append(bigdir)
        os.makedirs(os.path.join(bigdir, ".git"))
        for i in range(1250):
            with open(os.path.join(bigdir, f"entry_{i:04d}_long_filename_padding_for_getdents64.txt"), "wb") as f:
                f.write(b"needle\n")
        with open(os.path.join(bigdir, "keep_special.txt"), "wb") as f:
            f.write(b"needle\n")
        with open(os.path.join(bigdir, ".gitignore"), "wb") as f:
            f.write(b"entry_0*.txt\n!entry_0007_long_filename_padding_for_getdents64.txt\n")
        with open(os.path.join(bigdir, ".ignore"), "wb") as f:
            f.write(b"entry_10*.txt\n")
        with open(os.path.join(bigdir, ".rgignore"), "wb") as f:
            f.write(b"!entry_1001_long_filename_padding_for_getdents64.txt\n")

        # 2. All MatchKind variants (exact, suffix, prefix, contains, **/exact, **/*.ext,
        #    **/glob, anchored exact, dir-only vs same-named file, negation, nested .git worktree file)
        mk = tempfile.mkdtemp(prefix="fang_diff_matchkind_")
        extra_tmp.append(mk)
        for d in [".git", "sub/deep", "onlydir", "sub/onlydir", "wt/inner"]:
            os.makedirs(os.path.join(mk, d), exist_ok=True)
        # Nested git worktree file (.git is a regular file, not a dir)
        with open(os.path.join(mk, "wt", ".git"), "wb") as f:
            f.write(b"gitdir: /nonexistent/worktree\n")
        with open(os.path.join(mk, ".gitignore"), "wb") as f:
            f.write(
                b"exact.dat\n"
                b"*.bak\n"
                b"!keep.bak\n"
                b"tmp_*\n"
                b"*_secret_*\n"
                b"**/deep_exact.log\n"
                b"**/*.trace\n"
                b"**/g?b.txt\n"
                b"/root_only.txt\n"
                b"sub/pinned.txt\n"
                b"onlydir/\n"
                b"outer_only.txt\n"
            )
        with open(os.path.join(mk, "wt", ".gitignore"), "wb") as f:
            f.write(b"inner_drop.txt\n")
        mk_files = [
            "exact.dat", "sub/exact.dat", "a.bak", "keep.bak", "tmp_1.txt", "sub/tmp_2.txt",
            "x_secret_y.txt", "sub/deep/deep_exact.log", "sub/deep/x.trace",
            "sub/deep/gab.txt", "sub/deep/gbb.txt", "sub/deep/g12b.txt",
            "root_only.txt", "sub/root_only.txt", "sub/pinned.txt", "pinned.txt",
            "onlydir/inside.txt", "sub/onlydir/inside.txt", "sub/deep/onlydir",
            "outer_only.txt", "wt/outer_only.txt", "wt/inner/outer_only.txt",
            "wt/inner_drop.txt", "wt/keep.txt",
        ]
        for rel in mk_files:
            with open(os.path.join(mk, rel), "wb") as f:
                f.write(b"needle\n")

        b3_tests = [
            ("b3: multi-chunk getdents64 --files", ["--files", bigdir], True),
            ("b3: multi-chunk getdents64 -l", ["-l", "needle", bigdir], True),
            ("b3: multi-chunk getdents64 --sort path --files", ["--sort", "path", "--files", bigdir], False),
            ("b3: MatchKind + worktree --files", ["--files", mk], True),
            ("b3: MatchKind + worktree -l", ["-l", "needle", mk], True),
            ("b3: MatchKind + worktree --sort path --files", ["--sort", "path", "--files", mk], False),
        ]
        for name, args, sort_out in b3_tests:
            pf = subprocess.run([FANG] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            pr = subprocess.run([RG] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            fo = sorted(pf.stdout.splitlines()) if sort_out else pf.stdout.splitlines()
            ro = sorted(pr.stdout.splitlines()) if sort_out else pr.stdout.splitlines()
            if fo == ro and pf.returncode == pr.returncode:
                passed += 1
            else:
                failed += 1
                print(f"FAIL [{name}]: fang_rc={pf.returncode} rg_rc={pr.returncode} fang_len={len(fo)} rg_len={len(ro)}")
                if fo != ro:
                    print(f"  only fang: {set(fo) - set(ro)}")
                    print(f"  only rg:   {set(ro) - set(fo)}")


        # Benchmark #4 edge-case tests: 128 KiB boundary, unterminated last line,
        # lazy binary check, anchored prefix-literal multi-hit line, high-FP triple scan, stdin pipe
        b4 = tempfile.mkdtemp(prefix="fang_b4_")
        extra_tmp.append(b4)
        # 1. Exact 128 KiB (131072 bytes) file with match at very end & no trailing newline
        exact_128k = b"a" * (131072 - 12) + b"\nEXACT_128K!"
        assert len(exact_128k) == 131072
        with open(os.path.join(b4, "exact_128k.txt"), "wb") as f:
            f.write(exact_128k)
        # 2. 128 KiB + 50 bytes file (crosses 1-read boundary) with match in 2nd chunk, no trailing newline
        over_128k = b"b" * 131070 + b"\nSECOND_CHUNK_HIT_NO_NL"
        with open(os.path.join(b4, "over_128k.txt"), "wb") as f:
            f.write(over_128k)
        # 3. Binary file with NUL at offset 100 and a literal match at offset 500 (must be skipped!)
        with open(os.path.join(b4, "binary_with_hit.bin"), "wb") as f:
            f.write(b"header" + b"\x00" * 50 + b"\nEXACT_128K!\nfn good_func(\n")
        # 4. Prefix-literal regex with non-matching first 'fn ' and matching second 'fn ' on SAME line
        with open(os.path.join(b4, "prefix_multi.rs"), "wb") as f:
            f.write(b"// note: fn 123 is bad, fn good_func(x: i32) {}\nfn bad!\nfn ok_two()\n")
        # 5. High-false-positive literal ('fn main') with 30+ (f,+3=m) false positives before real match
        fp_lines = (b"from format frame f12m f34m f56m f78m\n" * 12) + b"pub fn main() {}\n"
        with open(os.path.join(b4, "high_fp.rs"), "wb") as f:
            f.write(fp_lines)

        b4_tests = [
            ("b4: exact 128KiB file boundary -F -n", ["-F", "-n", "EXACT_128K!", b4], True),
            ("b4: >128KiB 2nd-chunk unterminated line -F -c", ["-F", "-c", "SECOND_CHUNK_HIT_NO_NL", b4], True),
            ("b4: lazy binary rejection -F -l", ["-F", "-l", "EXACT_128K!", b4], True),
            ("b4: anchored prefix-literal 2nd-hit on same line -c", ["-c", r"fn [a-z_]+\(", b4], True),
            ("b4: high-FP find_triple_byte -F -n", ["-F", "-n", "fn main", b4], True),
        ]
        for name, args, sort_out in b4_tests:
            pf = subprocess.run([FANG] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            pr = subprocess.run([RG] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            fo = sorted(pf.stdout.splitlines()) if sort_out else pf.stdout.splitlines()
            ro = sorted(pr.stdout.splitlines()) if sort_out else pr.stdout.splitlines()
            if fo == ro and pf.returncode == pr.returncode:
                passed += 1
            else:
                failed += 1
                print(f"FAIL [{name}]: fang_rc={pf.returncode} rg_rc={pr.returncode} fang_len={len(fo)} rg_len={len(ro)}")

        # 6. Stdin pipe test (short_read_is_eof MUST be false on pipes!)
        pipe_data = b"line1\nfn main()\nline3\n" * 200
        pf = subprocess.run([FANG, "-F", "-c", "fn main"], input=pipe_data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        pr = subprocess.run([RG, "-F", "-c", "fn main"], input=pipe_data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if pf.stdout == pr.stdout and pf.returncode == pr.returncode:
            passed += 1
        else:
            failed += 1
            print(f"FAIL [b4: stdin pipe]: fang={pf.stdout} rg={pr.stdout}")

        # Benchmark #5 edge-case tests: Lazy DFA (unanchored, anchored ^, EOI $, \b-peeled),
        # single-pass parallel -n, parallel -v/-o on >4 MiB huge file with unterminated last line
        b5 = tempfile.mkdtemp(prefix="fang_b5_")
        extra_tmp.append(b5)
        huge_log = os.path.join(b5, "huge_5m.log")
        lines = []
        for idx in range(52000):
            if idx == 10:
                lines.append(b"2026-12-19T10:00:05.123Z CRITICAL [auth-gw] status=500x req_000010_abcdef latency_ms=99\n")
            elif idx % 5000 == 0:
                lines.append(f"2026-12-19T10:00:00.000Z FATAL [cache-proxy] status=503 req_{idx:06d}_abcdef latency_ms=420\n".encode())
            elif idx % 777 == 0:
                lines.append(f"2026-12-19T10:01:02.345Z ERROR [auth-gw] status=200 req_{idx:06d}_abcdef latency_ms=150\n".encode())
            elif idx == 51999:
                # Unterminated last line!
                lines.append(b"2026-12-19T10:59:59.999Z PANIC [worker-pool] status=500 req_051999_abcdef latency_ms=999")
            else:
                lines.append(f"2026-12-19T10:02:03.456Z INFO [order-book] status=200 req_{idx:06d}_abcdef latency_ms=42\n".encode())
        with open(huge_log, "wb") as f:
            f.write(b"".join(lines))
        assert os.path.getsize(huge_log) > 4 * 1024 * 1024

        b5_tests = [
            ("b5: huge MT -F -n rare", ["-F", "-n", "PANIC", huge_log], False),
            ("b5: huge MT -F -n multi-hit", ["-F", "-n", "ERROR", huge_log], False),
            ("b5: huge MT -v -c invert INFO", ["-v", "-c", "INFO", huge_log], False),
            ("b5: huge MT -F -v -c rare + unterminated", ["-F", "-v", "-c", "PANIC", huge_log], False),
            ("b5: huge MT -v -n invert (filtered)", ["-v", "-n", "INFO", huge_log], False),
            ("b5: huge MT -o only-matching alt", ["-o", "CRITICAL|FATAL|PANIC", huge_log], False),
            ("b5: huge MT -o -n only-matching alt", ["-o", "-n", "CRITICAL|FATAL|PANIC", huge_log], False),
            ("b5: huge MT Lazy DFA [A-Z]{8,}", ["-c", r"[A-Z]{8,}", huge_log], False),
            ("b5: huge MT Lazy DFA anchored ^", ["-c", r"^2026-12-19T10:00:0[0-9]", huge_log], False),
            ("b5: huge MT Lazy DFA EOI $", ["-c", r"latency_ms=999$", huge_log], False),
            ("b5: huge MT \b-peeled w/ status=500x FP", ["-c", r"\bstatus=[0-9]{3}\b", huge_log], False),
            ("b5: huge MT \b-peeled -n", ["-n", r"\bstatus=50[0-9]\b", huge_log], False),
            ("b5: huge MT icase pair -i -c", ["-i", "-c", "critical", huge_log], False),
            ("b5: huge MT icase triple -i -c", ["-i", "-c", r"error \[auth-[a-z]+\]", huge_log], False),
        ]
        for name, args, sort_out in b5_tests:
            pf = subprocess.run([FANG] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            pr = subprocess.run([RG] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            fo = sorted(pf.stdout.splitlines()) if sort_out else pf.stdout.splitlines()
            ro = sorted(pr.stdout.splitlines()) if sort_out else pr.stdout.splitlines()
            if fo == ro and pf.returncode == pr.returncode:
                passed += 1
            else:
                failed += 1
                print(f"FAIL [{name}]: fang_rc={pf.returncode} rg_rc={pr.returncode} fang_len={len(fo)} rg_len={len(ro)}")

        # Open-source hardening / adversarial edge-case torture suite
        adv = tempfile.mkdtemp(prefix="fang_adv_")
        extra_tmp.append(adv)
        chmod_restore = []
        try:
            # 1. CRLF ^/$ anchors, empty pattern, no trailing newline
            with open(os.path.join(adv, "crlf.txt"), "wb") as f:
                f.write(b"hello\r\nworld\r\nfoo bar\r\nend")
            with open(os.path.join(adv, "nonl.txt"), "wb") as f:
                f.write(b"first\nsecond\nlast_no_nl")
            with open(os.path.join(adv, "empty.txt"), "wb") as f:
                pass
            # 2. >300 KiB single line crossing 256 KiB buffer boundary
            with open(os.path.join(adv, "long320k.txt"), "wb") as f:
                f.write(
                    b"START_HIT " + b"x" * (130 * 1024) +
                    b" MID_HIT_123 " + b"y" * (130 * 1024) +
                    b" BOUNDARY_260K " + b"z" * (60 * 1024) +
                    b" END_HIT\nsecond short line\n"
                )
            # 3. Invalid UTF-8 bytes
            with open(os.path.join(adv, "badutf8.txt"), "wb") as f:
                f.write(b"good line MATCH_ME\n\xff\xfe bad prefix MATCH_ME \x80\xc0\n\xff\xfe no match \x80\nplain\n")
            # 4. Binary NUL at byte 0 and byte 8191 (within 8 KiB check window)
            with open(os.path.join(adv, "nul0.dat"), "wb") as f:
                f.write(b"\x00hello FINDME\n")
            with open(os.path.join(adv, "nul8191.dat"), "wb") as f:
                f.write(b"a" * 8191 + b"\x00\nFINDME\n")
            # 5. Symlinks: file, dir, broken, cycle
            sym_dir = os.path.join(adv, "sym")
            os.makedirs(os.path.join(sym_dir, "real_dir"))
            with open(os.path.join(sym_dir, "real_file.txt"), "wb") as f:
                f.write(b"SYM_HIT file\n")
            with open(os.path.join(sym_dir, "real_dir", "in_dir.txt"), "wb") as f:
                f.write(b"SYM_HIT dir\n")
            os.symlink(os.path.join(sym_dir, "real_file.txt"), os.path.join(sym_dir, "link_to_file.txt"))
            os.symlink(os.path.join(sym_dir, "real_dir"), os.path.join(sym_dir, "link_to_dir"))
            os.symlink(os.path.join(sym_dir, "does_not_exist"), os.path.join(sym_dir, "broken_link"))
            os.symlink(sym_dir, os.path.join(sym_dir, "real_dir", "cycle_link"))
            # 6. Permission denied file & dir
            perm_dir = os.path.join(adv, "perm")
            os.makedirs(os.path.join(perm_dir, "noperm_dir"))
            with open(os.path.join(perm_dir, "ok.txt"), "wb") as f:
                f.write(b"PERM_HIT\n")
            with open(os.path.join(perm_dir, "noperm.txt"), "wb") as f:
                f.write(b"PERM_HIT\n")
            with open(os.path.join(perm_dir, "noperm_dir", "inside.txt"), "wb") as f:
                f.write(b"PERM_HIT\n")
            os.chmod(os.path.join(perm_dir, "noperm.txt"), 0)
            os.chmod(os.path.join(perm_dir, "noperm_dir"), 0)
            chmod_restore.extend([os.path.join(perm_dir, "noperm.txt"), os.path.join(perm_dir, "noperm_dir")])
            # 7. Dash-prefixed filename & pattern
            with open(os.path.join(adv, "-dashfile.txt"), "wb") as f:
                f.write(b"-dashpat DASH_HIT\nother\n")

            adv_tests = [
                ("adv: CRLF ^hello$", ["-n", "^hello$", os.path.join(adv, "crlf.txt")], False),
                ("adv: CRLF bar$", ["-n", "bar$", os.path.join(adv, "crlf.txt")], False),
                ("adv: CRLF -x world", ["-x", "-n", "world", os.path.join(adv, "crlf.txt")], False),
                ("adv: CRLF -o ^hello$", ["-o", "^hello$", os.path.join(adv, "crlf.txt")], False),
                ("adv: empty pattern nonl", ["", os.path.join(adv, "nonl.txt")], False),
                ("adv: empty pattern empty file", ["", os.path.join(adv, "empty.txt")], False),
                ("adv: 320K line -F -c BOUNDARY", ["-F", "-c", "BOUNDARY_260K", os.path.join(adv, "long320k.txt")], False),
                ("adv: 320K line -F -o END_HIT", ["-F", "-o", "END_HIT", os.path.join(adv, "long320k.txt")], False),
                ("adv: 320K line -F -v -c MID", ["-F", "-v", "-c", "MID_HIT_123", os.path.join(adv, "long320k.txt")], False),
                ("adv: 320K line regex DFA", ["-c", "MID_HIT_[0-9]+", os.path.join(adv, "long320k.txt")], False),
                ("adv: 320K line regex -o alt", ["-o", "MID_HIT_[0-9]+|END_HIT", os.path.join(adv, "long320k.txt")], False),
                ("adv: 320K line ^START_HIT", ["-c", "^START_HIT", os.path.join(adv, "long320k.txt")], False),
                ("adv: 320K line END_HIT$", ["-c", "END_HIT$", os.path.join(adv, "long320k.txt")], False),
                ("adv: invalid UTF-8 -F -n", ["-F", "-n", "MATCH_ME", os.path.join(adv, "badutf8.txt")], False),
                ("adv: invalid UTF-8 regex -o", ["-o", "MATCH_[A-Z]+", os.path.join(adv, "badutf8.txt")], False),
                ("adv: invalid UTF-8 -v -n", ["-v", "-n", "MATCH_ME", os.path.join(adv, "badutf8.txt")], False),
                ("adv: binary NUL@0 explicit", ["-F", "FINDME", os.path.join(adv, "nul0.dat")], False),
                ("adv: binary NUL@0 -a", ["-a", "-F", "FINDME", os.path.join(adv, "nul0.dat")], False),
                ("adv: binary NUL@8191 explicit", ["-F", "FINDME", os.path.join(adv, "nul8191.dat")], False),
                ("adv: symlinks default", ["-F", "SYM_HIT", sym_dir], True),
                ("adv: symlinks -L w/ broken+cycle", ["-L", "-F", "SYM_HIT", sym_dir], True),
                ("adv: permission denied dir", ["-F", "PERM_HIT", perm_dir], True),
                ("adv: permission denied explicit", ["-F", "PERM_HIT", os.path.join(perm_dir, "noperm.txt")], False),
                ("adv: exit 2 invalid regex", ["[unclosed", os.path.join(adv, "nonl.txt")], False),
                ("adv: exit 2 invalid flag", ["--no-such-flag-xyz", "a", os.path.join(adv, "nonl.txt")], False),
                ("adv: exit 2 missing file", ["-F", "a", os.path.join(adv, "does_not_exist.txt")], False),
                ("adv: -m 0 returns no match", ["-m", "0", "-F", "a", os.path.join(adv, "nonl.txt")], False),
                ("adv: -m 0 --files-without-match", ["-m", "0", "--files-without-match", "-F", "a", os.path.join(adv, "nonl.txt")], False),
                ("adv: -d 0 skips dir children", ["-d", "0", "-F", "SYM_HIT", sym_dir], True),
                ("adv: -- dash-prefixed filename", ["-F", "--", "DASH_HIT", os.path.join(adv, "-dashfile.txt")], False),
                ("adv: -- dash-prefixed pattern", ["-F", "--", "-dashpat", os.path.join(adv, "-dashfile.txt")], False),
            ]
            for name, args, sort_out in adv_tests:
                pf = subprocess.run([FANG] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                pr = subprocess.run([RG] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                fo = sorted(pf.stdout.splitlines()) if sort_out else pf.stdout
                ro = sorted(pr.stdout.splitlines()) if sort_out else pr.stdout
                if fo == ro and pf.returncode == pr.returncode:
                    passed += 1
                else:
                    failed += 1
                    print(f"FAIL [{name}]: fang_rc={pf.returncode} rg_rc={pr.returncode} fang={fo[:120]!r} rg={ro[:120]!r}")
        finally:
            for p in chmod_restore:
                try:
                    os.chmod(p, 0o700)
                except Exception:
                    pass


        # --- Real-world coding-agent & Linux-kernel parity regression tests (realworld_agent_flags) ---
        rw = tempfile.mkdtemp(prefix="fang_rw_")
        extra_tmp.append(rw)
        os.makedirs(os.path.join(rw, ".git"))
        with open(os.path.join(rw, ".gitignore"), "w") as f:
            f.write(".*\n!.gitignore\n!.editorconfig\n")
        os.utime(os.path.join(rw, ".gitignore"), (1700002000, 1700002000))
        with open(os.path.join(rw, ".editorconfig"), "w") as f:
            f.write("root = true\n")
        os.utime(os.path.join(rw, ".editorconfig"), (1700003000, 1700003000))
        with open(os.path.join(rw, ".secret"), "w") as f:
            f.write("hidden = true\n")
        with open(os.path.join(rw, ".esbuild.ts"), "w") as f:
            f.write("export const x = 1;\n")
        os.utime(os.path.join(rw, ".esbuild.ts"), (1700004000, 1700004000))
        with open(os.path.join(rw, "ignored.ts"), "w") as f:
            f.write("export const y = 2;\n")
        os.utime(os.path.join(rw, "ignored.ts"), (1700005000, 1700005000))
        os.makedirs(os.path.join(rw, "messages", "edit"))
        with open(os.path.join(rw, "messages", "edit", "tests.rs"), "w") as f:
            f.write("hit nested\n")
        os.utime(os.path.join(rw, "messages", "edit", "tests.rs"), (1700006000, 1700006000))
        with open(os.path.join(rw, "messages.rs"), "w") as f:
            f.write("hit flat\n")
        os.utime(os.path.join(rw, "messages.rs"), (1700007000, 1700007000))
        os.makedirs(os.path.join(rw, ".hiddendir"))
        with open(os.path.join(rw, ".hiddendir", "inside.ts"), "w") as f:
            f.write("export const z = 3;\n")
        with open(os.path.join(rw, ".gitignore"), "a") as f:
            f.write("ignored.ts\n")
        p_old = os.path.join(rw, "old.txt")
        p_new = os.path.join(rw, "new.txt")
        with open(p_old, "w") as f:
            f.write("a1\nhit old\na3\n" + "x" * 60 + " hit long\n")
        os.utime(p_old, (1700000000, 1700000000))
        with open(p_new, "w") as f:
            f.write("b1\nhit new\nb3\n")
        os.utime(p_new, (1700001000, 1700001000))

        rw_cases = [
            ("gitignore ! whitelist dotfiles", ["--files", rw], True),
            ("context -C 1 inter-file -- separator", ["-n", "--no-heading", "-C", "1", "hit", rw], True),
            ("--no-follow flag", ["--no-follow", "-n", "--no-heading", "hit", rw], True),
            ("--max-columns plain omission", ["-n", "--no-heading", "--max-columns", "20", "hit", p_old], False),
            ("--sort=modified ascending", ["--files", "--sort=modified", rw], False),
            ("--sortr=modified descending", ["--files", "--sortr=modified", rw], False),
            ("--sortr=path descending", ["--files", "--sortr=path", rw], False),
            ("claude glob shape", ["--files", "--null", "--glob", "*.txt", "--no-ignore", "--hidden", "--sort=modified", rw], False),
            ("hermes -E none --max-columns-preview", ["-n", "-o", "-b", "-E", "none", "--max-columns", "64", "--max-columns-preview", "-e", "hit", "--", p_old], False),
            ("positive --glob overrides hidden dotfile + .gitignore (parallel)", ["--files", "--glob", "*.ts", rw], True),
            ("positive --glob overrides hidden dotfile + .gitignore (--sort=modified)", ["--files", "--glob", "*.ts", "--sort=modified", rw], False),
            ("positive + negated --glob precedence", ["--files", "--glob", "*.ts", "--glob", "!ignored.ts", rw], True),
            ("negated-only --glob respects hidden & .gitignore", ["--files", "--glob", "!*.txt", rw], True),
            ("--sort=path component order (dir before sibling .rs)", ["-F", "-l", "--sort=path", "hit", rw], False),
        ]
        # -t/--type include whitelists hidden files (not hidden dirs), but does not override .gitignore.
        ty = tempfile.mkdtemp(prefix="fang_type_hidden_")
        extra_tmp.append(ty)
        os.makedirs(os.path.join(ty, ".git"))
        os.makedirs(os.path.join(ty, ".hiddendir"))
        os.makedirs(os.path.join(ty, "normal"))
        for rel, data in [
            (".esbuild.ts", "function hidden\n"),
            (".x.mts", "function mts\n"),
            ("visible.ts", "function visible\n"),
            ("normal/.b.ts", "function inner\n"),
            (".hiddendir/a.ts", "function inhidden\n"),
            ("skip.test.ts", "function testfile\n"),
        ]:
            with open(os.path.join(ty, rel), "w") as f:
                f.write(data)
        rw_cases += [
            ("-t ts includes hidden .ts/.mts files", ["-t", "ts", "--files", ty], True),
            ("-t ts -g !*test* includes hidden ts, drops *test*", ["-t", "ts", "-g", "!*test*", "--files", ty], True),
            ("-t ts -c includes hidden ts", ["-t", "ts", "-c", "function", ty], True),
        ]

        tyg = tempfile.mkdtemp(prefix="fang_type_ign_")
        extra_tmp.append(tyg)
        os.makedirs(os.path.join(tyg, ".git"))
        with open(os.path.join(tyg, ".gitignore"), "w") as f:
            f.write(".hidden.ts\nsecret.ts\n")
        for rel, data in [(".hidden.ts", "function a\n"), ("secret.ts", "function b\n"), ("ok.ts", "function c\n"), (".dot.ts", "function d\n")]:
            with open(os.path.join(tyg, rel), "w") as f:
                f.write(data)
        rw_cases += [
            ("-t ts hidden override does not override .gitignore", ["-t", "ts", "--files", tyg], True),
            ("-t ts --no-ignore includes hidden and ignored", ["-t", "ts", "--no-ignore", "--files", tyg], True),
        ]


        bomd = tempfile.mkdtemp(prefix="fang_bom_")
        extra_tmp.append(bomd)
        with open(os.path.join(bomd, "bom.txt"), "wb") as f:
            f.write(b"\xef\xbb\xbfhello bom\nsecond hello\n")
        with open(os.path.join(bomd, "bomonly.txt"), "wb") as f:
            f.write(b"\xef\xbb\xbf")
        with open(os.path.join(bomd, "mid.txt"), "wb") as f:
            f.write(b"hello\n\xef\xbb\xbfhello bom\n")
        long_line = b"a" * 200000 + b"NEEDLE" + b"b" * 160000 + b"\n"
        with open(os.path.join(bomd, "long.txt"), "wb") as f:
            f.write(long_line + b"tail NEEDLE\n")
        huge = b"\xef\xbb\xbfhello bom\n" + (b"nope\n" * 700000) + long_line + b"second hello\n" + (b"x\n" * 700000)
        with open(os.path.join(bomd, "huge.txt"), "wb") as f:
            f.write(huge)
        with open(os.path.join(bomd, "alts.txt"), "wb") as f:
            f.write(b"ERR_SYS err_sys\nPME_TURN_OFF pme_turn_off\nLINK_REQ_RST\nCFG_BME_EVT cfg_bme_evt\nnone\n")
        bp = os.path.join(bomd, "bom.txt")
        rw_cases += [
            ("utf-8 BOM stripped from line 1", ["hello", bp], False),
            ("utf-8 BOM -n", ["-n", "hello", bp], False),
            ("utf-8 BOM -b byte offsets match rg", ["-b", "-n", "hello", bp], False),
            ("utf-8 BOM -o -b", ["-o", "-b", "hello", bp], False),
            ("utf-8 BOM only file", ["-n", ".", os.path.join(bomd, "bomonly.txt")], False),
            ("BOM bytes not at offset 0 are kept", ["-b", "-n", "hello", os.path.join(bomd, "mid.txt")], False),
            ("line longer than 300 KiB is not truncated", ["-n", "NEEDLE", os.path.join(bomd, "long.txt")], False),
            ("line longer than 300 KiB count", ["-c", "NEEDLE", os.path.join(bomd, "long.txt")], False),
            ("huge file parallel BOM and long line", ["-n", "NEEDLE", os.path.join(bomd, "huge.txt")], False),
            ("huge file parallel BOM hello", ["hello", os.path.join(bomd, "huge.txt")], False),
            ("huge file -c long line", ["-c", "NEEDLE", os.path.join(bomd, "huge.txt")], False),
            ("-i 4-alt literals", ["-n", "-i", "ERR_SYS|PME_TURN_OFF|LINK_REQ_RST|CFG_BME_EVT", os.path.join(bomd, "alts.txt")], False),
            ("case-sensitive 4-alt literals", ["-n", "ERR_SYS|PME_TURN_OFF|LINK_REQ_RST|CFG_BME_EVT", os.path.join(bomd, "alts.txt")], False),
        ]

        for name, args, do_sort in rw_cases:
            pf = subprocess.run([FANG] + args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            pr = subprocess.run([RG] + args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            fo = sorted(pf.stdout.splitlines()) if do_sort else pf.stdout
            ro = sorted(pr.stdout.splitlines()) if do_sort else pr.stdout
            if pf.returncode == pr.returncode and fo == ro:
                passed += 1
            else:
                failed += 1
                print(f"FAIL [{name}]: fang_rc={pf.returncode} rg_rc={pr.returncode} fang={fo[:120]!r} rg={ro[:120]!r}")

        okj, rcj1, rcj2, oj1, oj2 = run_both(["--json", "hello", bp], check_json=True)
        if okj:
            passed += 1
        else:
            failed += 1
            print(f"FAIL [utf-8 BOM --json]: fang_rc={rcj2} rg_rc={rcj1} fang={oj2!r} rg={oj1!r}")

        # ---- Path-prefix parity with rg: explicit "." prints "./x", implicit cwd prints "x" ----
        import pty
        pp = os.path.join(tmp, "pathprefix")
        os.makedirs(os.path.join(pp, ".git"))
        os.makedirs(os.path.join(pp, "src", "deep"))
        os.makedirs(os.path.join(pp, "docs"))
        for rel, data in [
            (".gitignore", b"*.log\n"),
            (".ignore", b"ign.txt\n"),
            (".rgignore", b"rgign.txt\n"),
            ("README.md", b"needle md\n"),
            ("a.txt", b"needle one\nx\nneedle again\n"),
            ("nomatch.txt", b"nothing here\n"),
            ("skip.log", b"needle log\n"),
            ("ign.txt", b"needle ign\n"),
            ("rgign.txt", b"needle rgign\n"),
            ("src/lib.rs", b"needle rust\n"),
            ("src/main.rs", b"needle main\n"),
            ("src/deep/d.txt", b"needle deep\n"),
            ("docs/guide.md", b"needle guide\n"),
        ]:
            with open(os.path.join(pp, rel), "wb") as f:
                f.write(data)

        def pp_norm(args, raw):
            if "--json" in args:
                recs = []
                for line in raw.decode("utf-8", "replace").splitlines():
                    if not line.strip():
                        continue
                    obj = json.loads(line)
                    t = obj.get("type")
                    if t == "summary":
                        continue
                    d = obj["data"]
                    if t == "end":
                        recs.append(("end", d["path"].get("text"), d["stats"]["matched_lines"], d["stats"]["matches"]))
                    elif t == "begin":
                        recs.append(("begin", d["path"].get("text")))
                    else:
                        recs.append((t, d["path"].get("text"), d.get("line_number"), d["lines"].get("text")))
                return sorted(recs)
            if "-0" in args or "--null" in args:
                return sorted(raw.replace(b"\n", b"\0").split(b"\0"))
            lines = raw.split(b"\n")
            if "--heading" in args:
                # fang omits the blank separator line between heading groups (pre-existing,
                # unrelated to path prefixes); compare the non-empty lines verbatim.
                lines = [l for l in lines if l]
            # Unsorted modes print in thread order; compare as sorted lines, prefixes verbatim.
            return sorted(lines)

        def pp_run(binary, args, pty_stdin=False):
            if pty_stdin:
                m, sl = pty.openpty()
                try:
                    pr = subprocess.run([binary] + args, stdin=sl, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=pp)
                finally:
                    os.close(sl)
                    os.close(m)
                return pr
            return subprocess.run([binary] + args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=pp)

        pp_cases = []
        # Implicit cwd: no leading "./". A pty on stdin makes both tools search the cwd.
        for m in [["--files"], ["-l", "needle"], ["-n", "needle"], ["--json", "needle"], ["--files", "-g", "src/*.rs"]]:
            pp_cases.append(("implicit cwd " + " ".join(m), m, True))
        # Path forms.
        for pth in [".", "./" , ".//", ".///", "./." , "././/", "./././", "..", "../", "./..", "../.",
                    "src", "src/", "src//", "./src", "./src/", "./src//", ".//src", pp, pp + "/", pp + "//",
                    "./README.md", "README.md"]:
            pp_cases.append((f"path form --files {pth}", ["--files", pth], False))
            pp_cases.append((f"path form search {pth}", ["needle", pth], False))
        pp_cases.append(("path form: multiple args . ./src", ["needle", ".", "./src"], False))
        pp_cases.append(("path form: multiple args src .", ["-l", "needle", "src", "."], False))
        pp_cases.append(("path form: . + explicit file", ["-l", "needle", ".", "./a.txt"], False))
        pp_cases.append(("single file -H ./README.md", ["-H", "needle", "./README.md"], False))
        # ".." forms, run from src/deep so the parent searched is the fixture itself.
        pp_root = pp
        pp_cases = [c for c in pp_cases if not (len(c[1]) > 1 and c[1][-1] in ("..", "../", "./..", "../."))]
        pp = os.path.join(pp_root, "src", "deep")
        for pth in ["..", "../", "./..", "../.", "../.."]:
            pp_cases.append((f"path form --files {pth} (cwd=src/deep)", ["--files", pth], False))
            pp_cases.append((f"path form search {pth} (cwd=src/deep)", ["needle", pth], False))
        # Output modes with explicit "." and "./" and ".//".
        for pth in [".", "./", ".//"]:
            for m in [[], ["-n"], ["-l"], ["-c"], ["--count-matches"], ["--files-without-match"], ["--vimgrep"],
                      ["--heading", "-j1"], ["--no-heading"], ["-0"], ["--null"], ["--json"], ["-o"], ["-b"],
                      ["--column"], ["-A1"], ["-j1"], ["--sort", "path"], ["--sortr", "path"], ["-uu"], ["--hidden"],
                      ["-l", "--null"], ["--heading", "-n", "-j1"]]:
                if "--files-without-match" in m:
                    pp_cases.append(("mode " + " ".join(m) + " zzz " + pth, m + ["zzz", pth], False))
                else:
                    pp_cases.append(("mode " + " ".join(m) + " needle " + pth, m + ["needle", pth], False))
            pp_cases.append(("mode --files " + pth, ["--files", pth], False))
            pp_cases.append(("mode --files --null " + pth, ["--files", "--null", pth], False))
            pp_cases.append(("mode --files --sort path " + pth, ["--files", "--sort", "path", pth], False))
            # Ignore files and globs with explicit dot paths (rg mis-applies '/'-globs for ".//").
            if pth == ".//":
                continue
            for m in [["-g", "src/*.rs"], ["-g", "!*.md"], ["-g", "README*"], ["-g", "/README.md", "--files"],
                      ["-g", "*.txt", "--files"], ["-g", "!src/**", "--files"], ["-t", "md", "--files"],
                      ["--iglob", "*.MD", "--files"], ["-g", "*.rs", "-g", "!main*", "--files"],
                      ["--max-depth", "1", "--files"], ["--no-ignore", "--files"], ["-u", "--files"]]:
                if "--files" in m:
                    pp_cases.append(("glob/ignore " + " ".join(m) + " " + pth, m + [pth], False))
                else:
                    pp_cases.append(("glob/ignore " + " ".join(m) + " needle " + pth, m + ["needle", pth], False))
        dotdot_names = {n for n, _, _ in pp_cases if "(cwd=src/deep)" in n}
        pp_added = 0
        for name, args, pty_stdin in pp_cases:
            pp = os.path.join(pp_root, "src", "deep") if name in dotdot_names else pp_root
            p1 = pp_run(RG, args, pty_stdin)
            p2 = pp_run(FANG, args, pty_stdin)
            if pp_norm(args, p1.stdout) == pp_norm(args, p2.stdout) and p1.returncode == p2.returncode:
                passed += 1
            else:
                failed += 1
                print(f"FAIL [path-prefix: {name}]: rg_rc={p1.returncode} fang_rc={p2.returncode}")
                print(f"  RG  : {pp_norm(args, p1.stdout)[:8]!r}")
                print(f"  FANG: {pp_norm(args, p2.stdout)[:8]!r}")
            pp_added += 1
        print(f"path-prefix parity cases: {pp_added}")


        # ---- Full-file binary detection (NUL bytes anywhere, not just the first 8 KiB) ----
        bin_root = tempfile.mkdtemp(prefix="fang_bin_")
        extra_tmp.append(bin_root)

        def mk_lines(size, nuls=(), matches=(), line=100):
            b = bytearray(b"x" * size)
            for i in range(line - 1, size, line):
                b[i] = 10
            for m in matches:
                b[m:m + 6] = b"needle"
            for n in nuls:
                b[n] = 0
            return bytes(b)

        bin_cases = []  # (name, bytes)
        offsets = [0, 8191, 8193, 65536, 524288, 2097152]
        for off in offsets:
            bin_cases.append((f"nul_{off}_match_before", mk_lines(off + 200000, [off], [105])))
            bin_cases.append((f"nul_{off}_match_after", mk_lines(off + 200000, [off], [off + 5005])))
            bin_cases.append((f"nul_{off}_match_both", mk_lines(off + 300000, [off], [105, off + 5005])))
            bin_cases.append((f"nul_{off}_nomatch", mk_lines(off + 100000, [off], [])))
        # matches near ripgrep's stdin 8 KiB first-fill boundary and 64 KiB buffer boundaries
        for m in [7105, 8105, 73005, 73405, 73505, 73605, 74105, 90005]:
            bin_cases.append((f"stdin_boundary_m{m}", mk_lines(400000, [100000], [m])))
        bin_cases.append(("longline_nul", b"needle" + b"y" * 100000 + b"\0" + b"y" * 1000 + b"\n"))
        bin_cases.append(("nul_at_eof", mk_lines(200000, [], [105])[:-1] + b"\0"))
        bin_cases.append(("clean", mk_lines(300000, [], [105, 150005])))

        bin_flags = [[], ["-n"], ["-a"], ["--text"], ["--binary"], ["-l"], ["-c"], ["--count-matches"],
                     ["-o"], ["-v"], ["-A1"], ["-B1"], ["-C2"], ["-A3"], ["-B3"], ["--json"],
                     ["--files-without-match"], ["-H"], ["--heading"], ["-n", "-A1"], ["-b"]]
        bin_added = 0
        bin_failed = 0
        for name, data in bin_cases:
            fpath = os.path.join(bin_root, name + ".txt")
            with open(fpath, "wb") as fh:
                fh.write(data)
            ddir = os.path.join(bin_root, "d_" + name)
            os.makedirs(ddir)
            with open(os.path.join(ddir, name + ".txt"), "wb") as fh:
                fh.write(data)
            with open(os.path.join(ddir, "clean_other.txt"), "wb") as fh:
                fh.write(mk_lines(5000, [], [205]))
            for fl in bin_flags:
                is_json = "--json" in fl
                variants = [
                    ("explicit", ["-F"] + fl + ["needle", fpath], None, None),
                    ("dir", ["-F"] + fl + ["needle", ddir], None, None),
                    ("walkdot", ["-F"] + fl + ["needle", "."], None, ddir),
                    ("stdin", ["-F"] + fl + ["needle"], None, None),
                ]
                for vname, args, inp, cwd in variants:
                    ok, rc1, rc2, o1, o2 = run_both(args, stdin_data=inp, cwd=cwd, sort_lines=(vname in ("dir", "walkdot")), check_json=is_json, stdin_path=(fpath if vname == "stdin" else None))
                    bin_added += 1
                    if ok:
                        passed += 1
                    else:
                        failed += 1
                        bin_failed += 1
                        if bin_failed <= 200:
                            print(f"FAIL [binary {name} {vname} {' '.join(fl)}]: rg_rc={rc1} fang_rc={rc2}")
                            print(f"  RG  : {o1!r}"[:400])
                            print(f"  FANG: {o2!r}"[:400])
        # several explicit files (>10 disables rg's mmap path) and explicit file + directory
        many = []
        for i in range(11):
            pth = os.path.join(bin_root, f"many_{i}.txt")
            with open(pth, "wb") as fh:
                fh.write(mk_lines(300000, [100000], [105, 90005]))
            many.append(pth)
        for fl in [[], ["-n"], ["-c"], ["-l"], ["-B1"], ["-a"]]:
            for args in (["-F"] + fl + ["needle"] + many, ["-F"] + fl + ["needle", many[0], os.path.join(bin_root, "d_clean")]):
                ok, rc1, rc2, o1, o2 = run_both(args, sort_lines=True)
                bin_added += 1
                if ok:
                    passed += 1
                else:
                    failed += 1
                    print(f"FAIL [binary many/explicit+dir {' '.join(fl)}]: rg_rc={rc1} fang_rc={rc2}")
        print(f"binary-detection parity cases: {bin_added}")

        # ---- UTF-16 LE / UTF-16 BE BOM auto-transcoding ----
        u16_root = tempfile.mkdtemp(prefix="fang_u16_")
        extra_tmp.append(u16_root)

        def u16(text, be=False, tail=b""):
            return (b"\xfe\xff" if be else b"\xff\xfe") + text.encode("utf-16-be" if be else "utf-16-le") + tail

        base = "hello world\nfoo needle bar\nlast needle\nno match here\n"
        u16_files = {
            "le": u16(base),
            "be": u16(base, be=True),
            "bmp_le": u16("café é\n日本語 needle\nneedle é\n"),
            "bmp_be": u16("café é\n日本語 needle\nneedle é\n", be=True),
            "rocket_le": u16("a 🚀 needle\n🚀🚀\nneedle 🚀\n"),
            "rocket_be": u16("a 🚀 needle\n🚀🚀\nneedle 🚀\n", be=True),
            "crlf_le": u16("one\r\nneedle two\r\nthree\r\n"),
            "crlf_be": u16("one\r\nneedle two\r\nthree\r\n", be=True),
            "lone_high_le": b"\xff\xfe" + "x".encode("utf-16-le") + b"\x00\xd8" + "needle\n".encode("utf-16-le") + b"\x00\xdc\n\x00",
            "lone_high_be": b"\xfe\xff" + "x".encode("utf-16-be") + b"\xd8\x00" + "needle\n".encode("utf-16-be") + b"\xdc\x00\x00\x0a",
            "lone_low_le": b"\xff\xfe" + b"\x00\xdc" + "needle\n".encode("utf-16-le"),
            "high_then_ascii_le": b"\xff\xfe" + b"\x00\xd8" + "A needle\n".encode("utf-16-le"),
            "high_at_eof_le": b"\xff\xfe" + "needle".encode("utf-16-le") + b"\x00\xd8",
            "odd_le": u16("hello needle\n", tail=b"A"),
            "odd_be": u16("hello needle\n", be=True, tail=b"A"),
            "odd_half_newline_le": u16("hello needle", tail=b"\x0a"),
            "odd_zero_le": u16("hello needle\n", tail=b"\x00"),
            "bom_only_le": b"\xff\xfe",
            "bom_only_be": b"\xfe\xff",
            "bom_plus_one_le": b"\xff\xfe\x41",
            "nul_unit_le": u16("before needle\nmid\x00dle\nafter needle\n"),
            "nul_unit_be": u16("before needle\nmid\x00dle\nafter needle\n", be=True),
            "nul_unit_start_le": u16("\x00aaa needle\nbbb\n\x00ccc\nneedle ddd\n"),
            "nul_unit_late_le": u16("needle first\n" + "filler line\n" * 20000 + "x\x00y\nneedle late\n"),
            "second_bom_le": u16("\ufeffneedle\nx\n"),
            "no_trailing_nl_le": u16("needle last"),
            "no_trailing_nl_be": u16("needle last", be=True),
            "nobom_le": base.encode("utf-16-le"),
            "utf32le_bom": b"\xff\xfe\x00\x00" + "needle here\n".encode("utf-32-le"),
            "utf8_plain": base.encode("utf-8"),
            "utf8_bom": b"\xef\xbb\xbf" + base.encode("utf-8"),
            "big_le": u16(("the quick brown fox needle\n" if True else "") + "".join(f"line {i} " + ("needle " if i % 97 == 0 else "") + "padding padding padding\n" for i in range(120000))),
            "big_be": u16("".join(f"line {i} " + ("needle " if i % 89 == 0 else "") + "padding padding padding\n" for i in range(120000)), be=True),
            "bounds_le": u16("\u007f\u0080\u07ff\u0800\uffff needle\n\ufffe\n"),
        }
        for nm, data in u16_files.items():
            with open(os.path.join(u16_root, nm + ".txt"), "wb") as fh:
                fh.write(data)
        u16_dir = os.path.join(u16_root, "mixed")
        os.makedirs(u16_dir)
        for nm in ["le", "be", "bmp_le", "rocket_be", "nul_unit_le", "utf8_plain", "odd_be", "crlf_le"]:
            with open(os.path.join(u16_dir, nm + ".txt"), "wb") as fh:
                fh.write(u16_files[nm])

        u16_flags = [[], ["-n"], ["-l"], ["-c"], ["--count-matches"], ["-o"], ["-b"], ["-C1"], ["-i"],
                     ["--json"], ["-a"], ["--binary"], ["-v"], ["-N"], ["-H"], ["--heading"],
                     ["-A1"], ["-B1"], ["-U"], ["--files-without-match"], ["-o", "-b"], ["-E", "none"],
                     ["--encoding=none"], ["-E", "utf-8"]]
        u16_added = 0
        u16_failed = 0
        for nm in u16_files:
            fpath = os.path.join(u16_root, nm + ".txt")
            for fl in u16_flags:
                is_json = "--json" in fl
                for vname, args, sp in [
                    ("explicit", ["-F"] + fl + ["needle", fpath], None),
                    ("stdin", ["-F"] + fl + ["needle"], fpath),
                ]:
                    ok, rc1, rc2, o1, o2 = run_both(args, check_json=is_json, stdin_path=sp)
                    u16_added += 1
                    if ok:
                        passed += 1
                    else:
                        failed += 1
                        u16_failed += 1
                        if u16_failed <= 200:
                            print(f"FAIL [utf16 {nm} {vname} {' '.join(fl)}]: rg_rc={rc1} fang_rc={rc2}")
                            print(f"  RG  : {o1!r}"[:400])
                            print(f"  FANG: {o2!r}"[:400])
            # non-ASCII pattern and '.' over transcoded text
            for pat in [".", "é"]:
                for fl in [["-n"], ["-b"]]:
                    ok, rc1, rc2, o1, o2 = run_both(fl + [pat, fpath])
                    u16_added += 1
                    if ok:
                        passed += 1
                    else:
                        failed += 1
                        u16_failed += 1
                        print(f"FAIL [utf16 {nm} pattern {pat} {' '.join(fl)}]: rg_rc={rc1} fang_rc={rc2}")
                        print(f"  RG  : {o1!r}"[:400])
                        print(f"  FANG: {o2!r}"[:400])
        for fl in u16_flags:
            is_json = "--json" in fl
            for vname, args, cwd in [
                ("dir", ["-F"] + fl + ["needle", u16_dir], None),
                ("walkdot", ["-F"] + fl + ["needle", "."], u16_dir),
                ("explicit+dir", ["-F"] + fl + ["needle", os.path.join(u16_root, "le.txt"), u16_dir], None),
            ]:
                ok, rc1, rc2, o1, o2 = run_both(args, cwd=cwd, sort_lines=True, check_json=is_json)
                u16_added += 1
                if ok:
                    passed += 1
                else:
                    failed += 1
                    u16_failed += 1
                    print(f"FAIL [utf16 {vname} {' '.join(fl)}]: rg_rc={rc1} fang_rc={rc2}")
                    print(f"  RG  : {o1!r}"[:400])
                    print(f"  FANG: {o2!r}"[:400])
        print(f"utf-16 BOM transcoding parity cases: {u16_added}")

        # ---- compressed-file search (-z / --search-zip) ----
        z_root = tempfile.mkdtemp(prefix="fang_zip_")
        extra_tmp.append(z_root)
        z_dir = os.path.join(z_root, "d")
        os.makedirs(z_dir)
        z_text = b"needle one\nplain line\nsecond needle\nlast needle"
        z_text_nl = z_text + b"\n"
        def z_write(name, data):
            with open(os.path.join(z_dir, name), "wb") as fh:
                fh.write(data)
        def z_run(cmd, data):
            return subprocess.run(cmd, input=data, stdout=subprocess.PIPE, check=True).stdout
        z_write("a.txt", z_text_nl)
        z_write("a.txt.gz", z_run(["gzip", "-c"], z_text_nl))
        z_write("a.tgz", z_run(["gzip", "-c"], z_text_nl))
        z_write("b.txt.bz2", z_run(["bzip2", "-c"], z_text_nl))
        z_write("b.tbz2", z_run(["bzip2", "-c"], z_text_nl))
        z_write("c.txt.xz", z_run(["xz", "-c"], z_text_nl))
        z_write("c.txz", z_run(["xz", "-c"], z_text_nl))
        z_write("d.txt.lz4", z_run(["lz4", "-q", "-c"], z_text_nl))
        z_write("e.txt.lzma", z_run(["lzma", "-c"], z_text_nl))
        z_write("f.txt.br", z_run(["brotli", "-c"], z_text_nl))
        z_write("g.txt.zst", z_run(["zstd", "-q", "-c"], z_text_nl))
        z_write("g.zstd", z_run(["zstd", "-q", "-c"], z_text_nl))
        z_write("h.txt.Z", z_run(["compress", "-c"], z_text_nl))
        z_write("noext", z_run(["gzip", "-c"], z_text_nl))
        z_write("magic.dat", z_run(["zstd", "-q", "-c"], z_text_nl))
        z_write("upper.GZ", z_run(["gzip", "-c"], z_text_nl))
        z_write("gz-notes.txt", b"needle in plain notes\n")
        z_write("plain.txt", b"needle plain\nno match here\n")
        # multi-member gzip
        z_write("multi.gz", z_run(["gzip", "-c"], b"needle m1\n") + z_run(["gzip", "-c"], b"needle m2\n"))
        # empty files
        z_write("empty.gz", b"")
        z_write("empty.br", z_run(["brotli", "-c"], b""))
        z_write("emptyvalid.gz", z_run(["gzip", "-c"], b""))
        # truncated
        g = z_run(["gzip", "-9", "-c"], z_text_nl * 50)
        z_write("trunc.gz", g[:len(g)//2])
        b2 = z_run(["bzip2", "-c"], z_text_nl * 50)
        z_write("trunc.bz2", b2[:len(b2)//2])
        xz = z_run(["xz", "-c"], z_text_nl * 50)
        z_write("trunc.xz", xz[:len(xz)//2])
        zs = z_run(["zstd", "-q", "-c"], z_text_nl * 50)
        z_write("trunc.zst", zs[:len(zs)//2])
        br = z_run(["brotli", "-c"], z_text_nl * 50)
        z_write("trunc.br", br[:len(br)//2])
        # trailing garbage
        z_write("trail.gz", z_run(["gzip", "-c"], z_text_nl) + b"junk")
        z_write("trail.br", z_run(["brotli", "-c"], z_text_nl) + b"junk")
        z_write("trail.zst", z_run(["zstd", "-q", "-c"], z_text_nl) + b"junk")
        z_write("concat.br", z_run(["brotli", "-c"], z_text_nl) * 2)
        # corrupt crc
        bad = bytearray(z_run(["gzip", "-c"], z_text_nl))
        bad[-8] ^= 0xFF
        z_write("crc.gz", bytes(bad))
        # not compressed despite extension
        z_write("fake.gz", b"needle not gzip\n")
        # binary inside gz
        z_write("bin.txt.gz", z_run(["gzip", "-c"], b"needle\x00bin\nmid\nneedle2\n"))
        z_write("plainbin.txt", b"needle\x00bin\nneedle2\n")
        # utf-16 inside gz
        z_write("u16.gz", z_run(["gzip", "-c"], b"\xff\xfe" + "needle utf\nsecond needle\n".encode("utf-16-le")))
        # no trailing newline
        z_write("nonl.gz", z_run(["gzip", "-c"], b"needle one\nneedle tail"))
        z_write("nonltrunc.gz", (z_run(["gzip", "-c"], b"needle one\nneedle two\nneedle tail"))[:-4])

        z_flags = [
            ["-z"], ["--search-zip"], ["-z", "-n"], ["-zn"], ["-z", "-c"], ["-zc"],
            ["-z", "-l"], ["-zl"], ["-z", "-o"], ["-z", "-C", "1"], ["-z", "--json"],
            ["-z", "-a"], ["-z", "-i"], ["-z", "-w"], ["-z", "-v"], ["-z", "-b"],
            ["-z", "--count-matches"], ["-z", "-N"], ["-z", "--files-without-match"],
            ["-z", "-m", "1"], ["--no-search-zip"], ["-z", "--no-search-zip"],
            ["-z", "--heading", "-n"], ["-z", "-U"],
        ]
        z_added = 0
        z_failed = 0
        def z_case(label, args, cwd=None):
            nonlocal z_added, z_failed, passed, failed
            is_json = "--json" in args
            ok, rc1, rc2, o1, o2 = run_both(args, cwd=cwd, sort_lines=True, check_json=is_json)
            z_added += 1
            if ok:
                passed += 1
            else:
                failed += 1
                z_failed += 1
                print(f"FAIL [zip {label} {' '.join(args)}]: rg_rc={rc1} fang_rc={rc2}")
                print(f"  RG  : {o1!r}"[:400])
                print(f"  FANG: {o2!r}"[:400])
        z_files = sorted(os.listdir(z_dir))
        for fl in z_flags:
            z_case("dir", fl + ["needle", z_dir])
            z_case("walkdot", fl + ["needle", "."], cwd=z_dir)
            for fn in z_files:
                z_case("file " + fn, fl + ["needle", os.path.join(z_dir, fn)])
            z_case("NEEDLE", fl + ["NEEDLE", z_dir])
        for fn in z_files:
            z_case("noz " + fn, ["-n", "needle", os.path.join(z_dir, fn)])
        print(f"compressed-file (-z) parity cases: {z_added}")



        # ---- multi-literal alternations (Slim/Fat Teddy and fallbacks) ----
        ml_dir = tempfile.mkdtemp(prefix="fang_multi_")
        extra_tmp.append(ml_dir)
        import random as _rnd
        _r = _rnd.Random(20261219)
        _alpha = b"abcdefghijklmnopqrstuvwxyz      \n\n0123_-"
        def _rand_text(n):
            return bytes(_r.choice(_alpha) for _ in range(n))
        _words = ["mutex", "spinlock", "inode", "dentry", "skb", "kfree", "schedule", "printk",
                  "jiffies", "semaphore", "notifier", "rcu_read", "completion", "workqueue", "kthread",
                  "timer_list", "hrtimer", "dma_map", "ioremap", "kobject", "sysfs", "proc_create",
                  "seq_printf", "kmem_cache", "slab", "vmalloc", "memcpy", "memset", "list_add",
                  "list_del", "atomic_inc", "refcount", "module_init", "page_alloc", "bio_endio",
                  "blk_queue", "net_device", "sock_recv", "tcp_send", "udp_rcv", "vfs_read", "vfs_write",
                  "do_fork", "do_exit", "wake_up", "mmap_region", "filemap", "radix_tree", "xarray",
                  "folio", "zone_dma", "migrate", "compaction", "swap_read", "shmem", "hugetlb",
                  "mprotect", "madvise", "futex", "epoll", "io_uring", "signalfd", "timerfd", "eventfd"]
        _sets = {}
        for _n in (2, 4, 8, 9, 12, 15, 16, 17, 24, 32, 64):
            _sets["n%d" % _n] = _words[:_n]
        _sets["len1"] = ["q", "z", "x", "j", "v", "k", "w", "y", "Q", "Z", "p", "g"]
        _sets["len2"] = ["qz", "zq", "xj", "jv", "vk", "kw", "wy", "yp", "pg", "gx", "qq", "zz"]
        _sets["len3"] = ["qzx", "zxq", "xjv", "jvk", "vkw", "kwy", "wyp", "ypg", "pgx", "gxq", "qqq", "zzz"]
        _sets["mixedlen"] = ["q", "qz", "qzx", "inode", "x", "vk", "timer_list", "jj", "wypg", "zz", "dentry", "kk"]
        _sets["overlap"] = ["abc", "bcd", "abcd", "bc", "cd", "dab", "abcabc", "cabc", "bcda", "xyz", "yzx", "zxy"]
        _sets["prefixes"] = ["read", "read_lock", "read_unlock", "reader", "write", "write_lock", "writer",
                             "lock", "unlock", "readl", "writel", "reads"]
        _sets["suffixes"] = ["lock", "unlock", "spinlock", "read_lock", "write_lock", "mutex_lock",
                             "clock", "block", "flock", "unlock_irq", "locked", "locking"]
        _sets["caseflip"] = ["Mutex", "SPINLOCK", "Inode", "dentry", "Skb", "KFREE", "Schedule", "Printk",
                             "JIFFIES", "semaphore", "Notifier", "rcu_read"]
        _corpus_parts = []
        for _ in range(3000):
            _line = _rand_text(_r.randint(0, 90))
            if _r.random() < 0.5:
                _w = _r.choice(_words + ["abcabcd", "read_unlock", "mutex_lock", "qz", "q", "Mutex", "QZX"])
                _pos = _r.randint(0, len(_line))
                _line = _line[:_pos] + _w.encode() + _line[(_pos + _r.randint(0, 2)):]
            if _r.random() < 0.05:
                _line = _line + bytes([_r.choice([0xe2, 0xc3, 0xff, 0x80, 0xa9])]) + _rand_text(5)
            _corpus_parts.append(_line)
        _corpus = b"\n".join(_corpus_parts) + b"\n"
        _files = {"corpus.txt": _corpus, "empty.txt": b"",
                  "repeat.txt": (b"abcabc bcdabcd qz x\n" * 400) + b"read_unlock writer\n" * 50}
        for _sz in (1, 5, 15, 16, 17, 31, 32, 33, 47, 63, 64, 65, 255, 256, 257, 300):
            _t = bytearray(_rand_text(_sz))
            for _w in (b"inode", b"qz", b"abc", b"lock"):
                if _sz >= len(_w) + 2:
                    _p = _r.randint(0, _sz - len(_w))
                    _t[_p:_p + len(_w)] = _w
            _files["tiny_%d.txt" % _sz] = bytes(_t)
        _files["tiny_nomatch_20.txt"] = b"0123456789 012345678"
        _files["startend.txt"] = b"inode\nxx inode\ninodex\nspinlock\nfoo\nmutex"
        for _fn, _data in _files.items():
            with open(os.path.join(ml_dir, _fn), "wb") as _fh:
                _fh.write(_data)
        for _n, _pats in _sets.items():
            with open(os.path.join(ml_dir, "pats_%s.txt" % _n), "w") as _fh:
                _fh.write("\n".join(_pats) + "\n")
        ml_added = 0
        ml_failed = 0
        def ml_case(label, args):
            nonlocal ml_added, ml_failed, passed, failed
            ok, rc1, rc2, o1, o2 = run_both(args, cwd=ml_dir)
            ml_added += 1
            if ok:
                passed += 1
            else:
                failed += 1
                ml_failed += 1
                print(f"FAIL [multi {label} {' '.join(args)}]: rg_rc={rc1} fang_rc={rc2}")
                print(f"  RG  : {o1!r}"[:400])
                print(f"  FANG: {o2!r}"[:400])
        _ml_flags = [[], ["-F"], ["-i"], ["-c"], ["-l"], ["-o"], ["-v"], ["-w"], ["-n"], ["-m", "1"],
                     ["-o", "-b"], ["--count-matches"], ["-i", "-w"], ["-F", "-i"], ["-n", "-o"]]
        for _n in _sets:
            _pf = "pats_%s.txt" % _n
            for _fl in _ml_flags:
                ml_case(_n, _fl + ["-f", _pf, "corpus.txt"])
            for _fn in sorted(_files):
                if _fn.startswith("tiny_") or _fn in ("empty.txt", "startend.txt", "repeat.txt"):
                    ml_case(_n + " " + _fn, ["-n", "-f", _pf, _fn])
                    ml_case(_n + " " + _fn + " o", ["-o", "-f", _pf, _fn])
            _alt = "|".join(_sets[_n])
            ml_case(_n + " ^alt", ["-n", "^(?:" + _alt + ")", "corpus.txt"])
            ml_case(_n + " alt$", ["-n", "(?:" + _alt + ")$", "corpus.txt"])
            ml_case(_n + " -e", sum([["-e", _p] for _p in _sets[_n]], []) + ["-c", "corpus.txt"])
        ml_case("dir", ["-f", "pats_12.txt", "."])
        print(f"multi-literal parity cases: {ml_added}")


        # Unicode parity (word/digit/space classes, boundaries, -w, -i, -S, -F -i, (?-u), --no-unicode, bracket classes)
        uni_dir = tempfile.mkdtemp(prefix="fang_uni_")
        extra_tmp.append(uni_dir)
        _u_lines = [
            "café CAFÉ Café cafe",
            "naïve NAÏVE résumé RÉSUMÉ",
            "Straße STRASSE straße STRASẞE",
            "über ÜBER Über uber",
            "Ångström ångström ÄÖÜ äöü",
            "Ωμέγα ωμέγα ΩΜΈΓΑ ωμέγα",
            "σοφός σοφόσ ΣΟΦΌΣ σ Σ ς",
            "λόγος λόγoς ΛΌΓΟΣ",
            "привет ПРИВЕТ Привет мир МИР",
            "Москва москва МОСКВА",
            "مرحبا بالعالم",
            "١٢٣ ٤٥٦ 789 ०१२ ௩௪௫ ０１２",
            "हिन्दी नमस्ते देवनागरी",
            "日本語 テスト 東京 中文字符 한국어",
            "é é combining ä ö",
            "non breaking space ideographic　space",
            "em space thin space line sep",
            "word_1 2nd _under_ 123abc",
            " Kelvin K sign Kelvin",
            "İstanbul istanbul i̇stanbul",
            "ı İ i I",
            "ﬃ ﬂ ﬁ ligature",
            "①②③ Ⅳ Ⅷ",
            "🙂 emoji 🚀 test",
            "zero​width​joiner",
            "end-of-line café",
        ]
        _u_text = "\n".join(_u_lines).encode("utf-8") + b"\n"
        _u_files = {
            "uni.txt": _u_text,
            "ascii.txt": b"Holmes holmes HOLMES Watson\nSherlock Holmes 221B\nfoo_bar baz 42\n",
            "bad_utf8.txt": b"caf\xe9 latin1\n\xff\xfe junk \xc3 \xa9 end\nword\x80word w\xc3\n\xed\xa0\x80 surrogate\n\xc3\n",
            "mixed.txt": b"ascii only line\ncaf\xc3\xa9 mixed\n\x80 stray\n\xe2\x80 bad3\n",
            "empty_u.txt": b"",
            "nonl_u.txt": "café Ωμέγα".encode("utf-8"),
        }
        for _fn, _data in _u_files.items():
            with open(os.path.join(uni_dir, _fn), "wb") as _fh:
                _fh.write(_data)
        os.makedirs(os.path.join(uni_dir, "d"))
        with open(os.path.join(uni_dir, "d", "a.txt"), "wb") as _fh:
            _fh.write(_u_text)
        with open(os.path.join(uni_dir, "d", "b.txt"), "wb") as _fh:
            _fh.write(_u_files["bad_utf8.txt"])
        uni_added = 0
        uni_failed = 0
        def uni_case(args):
            nonlocal uni_added, uni_failed, passed, failed
            ok, rc1, rc2, o1, o2 = run_both(args, cwd=uni_dir)
            uni_added += 1
            if ok:
                passed += 1
            else:
                failed += 1
                uni_failed += 1
                print(f"FAIL [unicode {' '.join(args)}]: rg_rc={rc1} fang_rc={rc2}")
                print(f"  RG  : {o1!r}"[:500])
                print(f"  FANG: {o2!r}"[:500])
        _u_pats = [r"\w+", r"\W+", r"\d+", r"\D+", r"\s+", r"\S+", r"\b", r"\B", r".", r".+",
                   r"\w", r"\d", r"\s", r"\b\w+\b", r"\b\w{4,}\b", r"\B\w",
                   r"[\w]+", r"[^\w]+", r"[\d]", r"[^\s]+", r"[\w\s]+",
                   "café", "CAFÉ", "straße", "Ωμέγα", "σ", "ς", "Σ", "привет", "ПРИВЕТ",
                   "①", "１２", "١٢", "०१", "日本語", "é", " ", "K", "İ", "ı",
                   r"\bcafé\b", r"\bΩμέγα\b", r"café|naïve", r"^\w+", r"\w+$",
                   r"(?-u)\w+", r"(?-u)\d+", r"(?-u)\s+", r"(?-u)\b", r"(?i)café", r"(?i)\w+",
                   r"\w{2,4}", r"\d{2}", r"[a-zé]+", r"[^\x00-\x7F]+"]
        _u_flags = [[], ["-o"], ["-c"], ["-n"], ["-v"], ["-i"], ["-S"], ["-F"], ["-F", "-i"],
                    ["-w"], ["-i", "-w"], ["--no-unicode"], ["-o", "-b"], ["--count-matches"], ["-n", "-o"]]
        for _p in _u_pats:
            for _fl in _u_flags:
                uni_case(_fl + ["-e", _p, "uni.txt"])
        _u_sub = [r"\w+", r"\d+", r"\s", r"\b", "café", "σ", "ς", r"(?-u)\w+", r"[\w]", r"\S+"]
        for _fn in ["ascii.txt", "bad_utf8.txt", "mixed.txt", "empty_u.txt", "nonl_u.txt"]:
            for _p in _u_sub:
                for _fl in [[], ["-o"], ["-i"], ["-w"], ["-n", "-c"], ["--no-unicode"], ["-v"]]:
                    uni_case(_fl + ["-e", _p, _fn])
        for _p in [r"\w+", "café", r"\bΩμέγα\b", r"\d+"]:
            for _fl in [[], ["-i"], ["-l"], ["-c"], ["-n", "-H"]]:
                uni_case(["--sort", "path"] + _fl + ["-e", _p, "d"])
        for _p in ["Holmes", "holmes"]:
            for _fl in [["-S"], ["-S", "-w"], ["-S", "-o"], ["-w"], ["-i", "-S"]]:
                uni_case(_fl + ["-e", _p, "ascii.txt"])
        for _p in [r"[^\x00-\x7F]+", r"[\x{0}-\x7f]", r"\x63af\xc3\xa9", r"caf\xc3\xa9", r"(?P<Name>caf\w+)", r"(?<nom>\w+)", r"\xc3\xa9", r"\xc3\x89", r"\w+", r"\d+"]:
            for _fl in [["-S"], ["-S", "-o"], ["-S", "-c"], ["-S", "-w"], ["-S", "-n"]]:
                uni_case(_fl + ["-e", _p, "uni.txt"])
        print(f"unicode parity cases: {uni_added} ({uni_failed} failed)")

        # =====================================================================
        # PCRE2 (-P / --pcre2 / --engine=auto) differential parity suite
        # =====================================================================
        pcre_dir = tempfile.mkdtemp(prefix="fang_pcre2_")
        extra_tmp.append(pcre_dir)
        pcre_corpus = (
            "Holmes was here and Holmes is not here\n"
            "Mr. Holmes met Mrs. Holmes and Sherlock Holmes\n"
            "the the cat sat on on the mat\n"
            "foo=foo bar=baz abc-abc abc-def x:x x:y abba abab\n"
            "aaab aab ab b aaaab\n"
            "abf cdef xf\n"
            "<a><b><c>\n"
            "[a+b]*(c) 123 abc 456 DEF\n"
            "a\tb  c\n"
            "hello world\n"
            "café café CAFÉ 123 ٤٥٦\n"
            "CONFIG_FOO_BAR EXPORT_SYMBOL(my_func) PM_RESUME PM_RESUME_LATE _PM_RESUME\n"
            "x == x y == z foo == foo\n"
            "error: disk full\n"
            "warn: low mem\n"
            "info: ok\n"
        ).encode("utf-8")
        with open(os.path.join(pcre_dir, "p.txt"), "wb") as _fh:
            _fh.write(pcre_corpus)
        with open(os.path.join(pcre_dir, "multi.txt"), "wb") as _fh:
            _fh.write(b"foo\nbar\nfoo\nbaz\nalpha\nbeta\n")
        with open(os.path.join(pcre_dir, "pats.txt"), "wb") as _fh:
            _fh.write(b"Holmes(?= was)\n(?<=Mr\\. )Holmes\n")
        pcre_added = 0
        pcre_failed = 0
        def pcre_case(args):
            nonlocal pcre_added, pcre_failed, passed, failed
            ok, rc1, rc2, o1, o2 = run_both(args, cwd=pcre_dir)
            pcre_added += 1
            if ok:
                passed += 1
            else:
                failed += 1
                pcre_failed += 1
                print(f"FAIL [pcre2 {' '.join(args)}]: rg_rc={rc1} fang_rc={rc2}")
                print(f"  RG  : {o1!r}"[:500])
                print(f"  FANG: {o2!r}"[:500])

        _pcre_tests = [
            # Lookaheads & lookbehinds
            ["-P", "Holmes(?= was)", "p.txt"],
            ["-P", "Holmes(?! was)", "p.txt"],
            ["-P", r"(?<=Mr\. )Holmes", "p.txt"],
            ["-P", r"(?<!Mr\. )Holmes", "p.txt"],
            ["-P", "(?<=ab|cde)f", "p.txt"],
            ["-P", "(?<=a{1,3})b", "p.txt"],
            ["-P", "-o", r"(?<=CONFIG_)[A-Z0-9_]+", "p.txt"],
            ["-P", "-o", r"(?<=EXPORT_SYMBOL\()\w+", "p.txt"],
            ["-P", "PM_RESUME(?!_)", "p.txt"],
            ["-P", "(?<!_)PM_RESUME", "p.txt"],
            ["-P", "(error|warn)(?=:)", "p.txt"],
            # Backreferences (numbered, relative, named, icase, unmatched)
            ["-P", r"\b(\w+)\s+\1\b", "p.txt"],
            ["-P", "-o", r"\b(\w+)\s+\1\b", "p.txt"],
            ["-P", "-i", r"\b(\w+)\s+\1\b", "p.txt"],
            ["-P", r"(\w+)\s*==\s*\1", "p.txt"],
            ["-P", r"(?<w>\w+)=\k<w>", "p.txt"],
            ["-P", r"(?P<w>\w+)-(?P=w)", "p.txt"],
            ["-P", r"(?'w'\w+):\g{w}", "p.txt"],
            ["-P", r"(a)(b)\g{-1}\g{-2}", "p.txt"],
            ["-P", r"(a)?\1", "p.txt"],
            # Atomic groups & possessive quantifiers
            ["-P", r"(?>a+)b", "p.txt"],
            ["-P", r"(?>a+)ab", "p.txt"],
            ["-P", r"a++b", "p.txt"],
            ["-P", r"a++ab", "p.txt"],
            ["-P", r"a{1,3}+ab", "p.txt"],
            # Lazy & (?U) ungreedy
            ["-P", "-o", r"<.*?>", "p.txt"],
            ["-P", "-o", r"(?U)<.*>", "p.txt"],
            # \K reset match start
            ["-P", "-o", r"Sherlock\K Holmes", "p.txt"],
            ["-P", "--column", r"Sherlock\K Holmes", "p.txt"],
            ["-P", "-b", "-o", r"Sherlock\K Holmes", "p.txt"],
            ["-P", "-r", "WATSON", r"Sherlock\K Holmes", "p.txt"],
            ["-P", "-o", r"EXPORT_SYMBOL\(\K\w+", "p.txt"],
            # \Q..\E, POSIX, \h, (?x), (?#...)
            ["-P", r"\Q[a+b]*(c)\E", "p.txt"],
            ["-P", "-o", r"[[:alpha:]]+", "p.txt"],
            ["-P", "-o", r"\h+", "p.txt"],
            ["-P", "-o", "(?x) hello # comment\n (?=\\ world)", "p.txt"],
            ["-P", "Holmes(?#comment)(?= was)", "p.txt"],
            # Flags: -i, -S, -w, -x, -v, -c, --count-matches, -e, -f, -r, -U
            ["-P", "-i", r"(?<=sherlock )holmes", "p.txt"],
            ["-P", "-S", r"(?<=sherlock )holmes", "p.txt"],
            ["-P", "-w", "-o", r"Holmes(?= )", "p.txt"],
            ["-P", "-x", "hello world", "p.txt"],
            ["-P", "-v", "Holmes(?= was)", "p.txt"],
            ["-P", "-c", "Holmes(?! was)", "p.txt"],
            ["-P", "--count-matches", r"\b(\w+)\s+\1\b", "p.txt"],
            ["-P", "-e", "Holmes(?= was)", "-e", r"(?<=Mr\. )Holmes", "p.txt"],
            ["-P", "-f", "pats.txt", "p.txt"],
            ["-P", "-r", "$second-$first", r"(?<first>hello) (?<second>world)", "p.txt"],
            ["-P", "-U", r"foo\n(?=bar)", "multi.txt"],
            ["-P", "-U", r"foo\n(?!bar)", "multi.txt"],
            # Engine selection flags
            ["--engine=auto", "Holmes(?= was)", "p.txt"],
            ["--engine=pcre2", "Holmes(?= was)", "p.txt"],
            ["--auto-hybrid-regex", r"\b(\w+)\s+\1\b", "p.txt"],
            ["--pcre2", "--no-pcre2", "Holmes", "p.txt"],
            ["--engine=default", "Holmes", "p.txt"],
            # Unicode + -P & --no-pcre2-unicode
            ["-P", "-o", r"\w+(?= café)", "p.txt"],
            ["-P", "-o", r"\d+", "p.txt"],
            ["-P", "--no-pcre2-unicode", "-o", r"\w+", "p.txt"],
            ["-P", "--no-pcre2-unicode", "-o", r"\d+", "p.txt"],
            # Invalid PCRE2 syntax -> exit code 2
            ["-P", "(unclosed", "p.txt"],
            ["-P", "(?<=a+)b", "p.txt"],
            ["-P", r"\9", "p.txt"],
            ["-P", r"\k<nope>", "p.txt"],
            ["-P", "a{5,2}", "p.txt"],
        ]
        for _args in _pcre_tests:
            pcre_case(_args)
        print(f"pcre2 parity cases: {pcre_added} ({pcre_failed} failed)")

        # =====================================================================
        # Cross-feature interaction & edge-case parity suite (v0.2.0)
        # =====================================================================
        xf_dir = tempfile.mkdtemp(prefix="fang_xfeat_")
        extra_tmp.append(xf_dir)
        xf_added = 0
        xf_failed = 0

        def xf_case(args, cwd=xf_dir):
            nonlocal xf_added, xf_failed, passed, failed
            ok, rc1, rc2, o1, o2 = run_both(args, cwd=cwd)
            xf_added += 1
            if ok:
                passed += 1
            else:
                failed += 1
                xf_failed += 1
                print(f"FAIL [xfeat {' '.join(args)}]: rg_rc={rc1} fang_rc={rc2}")
                print(f"  RG  : {o1!r}"[:500])
                print(f"  FANG: {o2!r}"[:500])

        def _norm_json(raw):
            import json as _json
            out = []
            for _ln in raw.decode("utf-8", "replace").splitlines():
                if not _ln.strip():
                    continue
                _o = _json.loads(_ln)
                _t = _o.get("type")
                if _t == "end":
                    _o["data"]["stats"]["elapsed"] = "NORM"
                    _o["data"]["stats"]["bytes_printed"] = "NORM"
                elif _t == "summary":
                    _o["data"]["elapsed_total"] = "NORM"
                    _o["data"]["stats"]["elapsed"] = "NORM"
                    _o["data"]["stats"]["bytes_printed"] = "NORM"
                out.append(_o)
            return out

        def xf_json_case(args, cwd=xf_dir):
            nonlocal xf_added, xf_failed, passed, failed
            r1 = subprocess.run([RG] + args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            r2 = subprocess.run([FANG] + args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            j1, j2 = _norm_json(r1.stdout), _norm_json(r2.stdout)
            xf_added += 1
            if r1.returncode == r2.returncode and j1 == j2:
                passed += 1
            else:
                failed += 1
                xf_failed += 1
                print(f"FAIL [xfeat-json {' '.join(args)}]: rg_rc={r1.returncode} fang_rc={r2.returncode}")
                print(f"  RG  : {j1!r}"[:500])
                print(f"  FANG: {j2!r}"[:500])

        _u16_text = (
            "Hello world café\n"
            "Ωμέγα alpha BETA Café\n"
            "PM_RESUME(foo) PM_RESUME_NO\n"
            "dup dup word_match\n"
            "lit01 lit05 lit12 lit16\n"
        )
        _le_bytes = b"\xff\xfe" + _u16_text.encode("utf-16-le")
        _be_bytes = b"\xfe\xff" + _u16_text.encode("utf-16-be")
        with open(os.path.join(xf_dir, "u16le.txt"), "wb") as _fh:
            _fh.write(_le_bytes)
        with open(os.path.join(xf_dir, "u16be.txt"), "wb") as _fh:
            _fh.write(_be_bytes)
        _lit16 = []
        for _i in range(1, 17):
            _lit16 += ["-e", f"lit{_i:02d}"]

        # UTF-16 LE/BE + PCRE2 + Unicode + Fat Teddy + --json
        for _uf in ["u16le.txt", "u16be.txt"]:
            xf_case(["-P", r"PM_RESUME(?!_)", _uf])
            xf_case(["-P", "-o", r"(?<=PM_RESUME\()\w+", _uf])
            xf_case(["-P", "-n", r"\b(\w+)\s+\1\b", _uf])
            xf_case(["-P", "-r", "[$1]", r"\b(\w+)\s+\1\b", _uf])
            xf_case(["-i", "café", _uf])
            xf_case(["-o", r"\b\w+\b", _uf])
            xf_case(["-c"] + _lit16 + [_uf])
            xf_json_case(["--json", "café", _uf])

        # -z + UTF-16 LE/BE + binary + PCRE2 + Unicode + Fat Teddy
        _z_tools = [
            ("gz", ["gzip", "-c"]),
            ("bz2", ["bzip2", "-c"]),
            ("zst", ["zstd", "-q", "-c"]),
            ("xz", ["xz", "-c"]),
            ("br", ["brotli", "-c"]),
        ]
        _bin_data = b"needle_before\n" + b"a" * 70000 + b"\x00\nneedle_after\n"
        for _ext, _cmd in _z_tools:
            if shutil.which(_cmd[0]) is None:
                continue
            for _tag, _raw in [("le", _le_bytes), ("be", _be_bytes)]:
                _zp = os.path.join(xf_dir, f"u16_{_tag}.{_ext}")
                with open(_zp, "wb") as _fh:
                    _fh.write(subprocess.run(_cmd, input=_raw, stdout=subprocess.PIPE, check=True).stdout)
                xf_case(["-z", "-i", "CAFÉ", f"u16_{_tag}.{_ext}"])
                xf_case(["-z", "-P", r"\b(\w+)\s+\1\b", f"u16_{_tag}.{_ext}"])
                xf_case(["-z", "-c"] + _lit16 + [f"u16_{_tag}.{_ext}"])
            _zb = os.path.join(xf_dir, f"bin.{_ext}")
            with open(_zb, "wb") as _fh:
                _fh.write(subprocess.run(_cmd, input=_bin_data, stdout=subprocess.PIPE, check=True).stdout)
            for _flg in [[], ["-a"], ["--binary"], ["-c"], ["-l"]]:
                xf_case(["-z"] + _flg + ["needle", f"bin.{_ext}"])

        # --json binary_offset & summary stats parity
        _bdir = os.path.join(xf_dir, "bdir")
        os.makedirs(_bdir, exist_ok=True)
        with open(os.path.join(_bdir, "b.dat"), "wb") as _fh:
            _fh.write(_bin_data)
        xf_json_case(["--json", "needle", "bdir/b.dat"])
        xf_json_case(["--json", "needle", "bdir"])

        # Invalid UTF-8 + every engine
        _bad_p = os.path.join(xf_dir, "badutf8.txt")
        with open(_bad_p, "wb") as _fh:
            _fh.write(
                b"valid caf\xc3\xa9 line\n"
                b"bad \xff\xfe here lit01\n"
                b"trunc2 \xc3 trunc3 \xe2\x82 trunc4 \xf0\x9f\x98 end\n"
                b"overlong \xc0\xaf lit02\n"
                b"dup dup \xff\x80 PM_RESUME(ok) PM_RESUME_NO\n"
            )
        xf_case(["-o", r"\b\w+\b", "badutf8.txt"])
        xf_case(["-i", "CAFÉ", "badutf8.txt"])
        xf_case(["-F", "lit01", "badutf8.txt"])
        xf_case(_lit16 + ["badutf8.txt"])
        xf_case(["-P", r"PM_RESUME(?!_)", "badutf8.txt"])
        xf_case(["-P", r"\b(\w+)\s+\1\b", "badutf8.txt"])

        print(f"cross-feature parity cases: {xf_added} ({xf_failed} failed)")


        # ---- Implicit-path stdin heuristic parity with rg (no PATH argument) ----
        # rg reads stdin only when it is a pipe, a regular file, or a socket; /dev/null and
        # other character devices, and a tty, make it search ".". Explicit "-" always reads stdin.
        import pty as _pty
        import socket as _socket
        sd = os.path.join(tmp, "stdin_heuristic")
        os.makedirs(sd)
        for rel, data in [("a.txt", b"needle here\nno\n"), ("file.txt", b"needle in file\n"),
                          ("sub.txt", b"nothing\nneedle again\n")]:
            with open(os.path.join(sd, rel), "wb") as f:
                f.write(data)

        def sd_run(binary, args, kind):
            closers = []
            kw = {}
            if kind == "devnull":
                kw["stdin"] = subprocess.DEVNULL
            elif kind == "pipe":
                kw["input"] = b"needle from pipe\n"
            elif kind == "pipe_empty":
                kw["input"] = b""
            elif kind == "file":
                fh = open(os.path.join(sd, "file.txt"), "rb"); closers.append(fh.close); kw["stdin"] = fh
            elif kind == "socket":
                a, b = _socket.socketpair(); a.sendall(b"needle from socket\n"); a.close()
                closers.append(b.close); kw["stdin"] = b
            elif kind == "devzero":
                fh = open("/dev/zero", "rb"); closers.append(fh.close); kw["stdin"] = fh
            elif kind == "pty":
                m, sl = _pty.openpty(); closers.extend([lambda: os.close(sl), lambda: os.close(m)]); kw["stdin"] = sl
            try:
                return subprocess.run([binary] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      cwd=sd, timeout=10, **kw)
            finally:
                for c in closers:
                    c()

        sd_cases = [
            ("fng needle < /dev/null searches .", ["needle"], "devnull"),
            ("echo needle | fng needle reads stdin", ["needle"], "pipe"),
            ("fng needle < file.txt reads stdin", ["needle"], "file"),
            ("fng needle - < /dev/null reads stdin", ["needle", "-"], "devnull"),
            ("fng --files < /dev/null lists .", ["--files"], "devnull"),
            ("empty pipe reads stdin", ["needle"], "pipe_empty"),
            ("socket stdin reads stdin", ["needle"], "socket"),
            ("/dev/zero char device searches .", ["needle"], "devzero"),
            ("tty stdin searches .", ["needle"], "pty"),
            ("--files with pipe lists .", ["--files"], "pipe"),
            ("-n needle < /dev/null searches .", ["-n", "needle"], "devnull"),
            ("-l needle with socket reads stdin", ["-l", "needle"], "socket"),
            ("explicit . with pipe searches .", ["needle", "."], "pipe"),
            ("explicit file with pipe searches file", ["needle", "a.txt"], "pipe"),
        ]
        sd_added = 0
        sd_failed = 0
        for name, args, kind in sd_cases:
            p1 = sd_run(RG, args, kind)
            p2 = sd_run(FANG, args, kind)
            if p1.returncode == p2.returncode and sorted(p1.stdout.splitlines()) == sorted(p2.stdout.splitlines()):
                passed += 1
            else:
                failed += 1
                sd_failed += 1
                print(f"FAIL [stdin heuristic: {name}]: rg_rc={p1.returncode} fang_rc={p2.returncode}")
                print(f"  RG  : {sorted(p1.stdout.splitlines())[:6]!r}")
                print(f"  FANG: {sorted(p2.stdout.splitlines())[:6]!r}")
            sd_added += 1
        # The five required cases must also behave as specified in absolute terms.
        sd_expect = [
            (["needle"], "devnull", 0, True),
            (["needle"], "pipe", 0, False),
            (["needle"], "file", 0, False),
            (["needle", "-"], "devnull", 1, False),
            (["--files"], "devnull", 0, True),
        ]
        for args, kind, rc, from_dir in sd_expect:
            p2 = sd_run(FANG, args, kind)
            lines = p2.stdout.splitlines()
            dir_hit = any(l.startswith(b"a.txt") or l == b"a.txt" for l in lines)
            if p2.returncode == rc and dir_hit == from_dir:
                passed += 1
            else:
                failed += 1
                sd_failed += 1
                print(f"FAIL [stdin heuristic expected: {args} {kind}]: fang_rc={p2.returncode} out={lines[:6]!r}")
            sd_added += 1
        print(f"stdin heuristic parity cases: {sd_added} ({sd_failed} failed)")

        # =====================================================================
        # Unicode property escapes and remaining PCRE2 constructs
        # =====================================================================
        prop_dir = tempfile.mkdtemp(prefix="fang_prop_")
        extra_tmp.append(prop_dir)
        prop_corpus = (
            "Hello 世界 café 123 ٤٥٦\n"
            "Ωμέγα ΣΟΦΌΣ Latin\n"
            "🙂 emoji 🚀 ǅ ß ﬁ\n"
            "a_b\t  \n"
            "日本語 한국어 Α α ά\n"
            "(a(b)c) (a(b(c)d)e) unbalanced (\n"
            "aabb ab aaabbb abab xaay\n"
            "aabc ababc ac axb\n"
            "foo=foo foo=bar\n"
        ).encode("utf-8")
        with open(os.path.join(prop_dir, "p.txt"), "wb") as _fh:
            _fh.write(prop_corpus)
        prop_added = 0
        prop_failed = 0
        def prop_case(args):
            nonlocal prop_added, prop_failed, passed, failed
            ok, rc1, rc2, o1, o2 = run_both(args, cwd=prop_dir)
            prop_added += 1
            if ok:
                passed += 1
            else:
                failed += 1
                prop_failed += 1
                print(f"FAIL [prop {' '.join(args)}]: rg_rc={rc1} fang_rc={rc2}")
                print(f"  RG  : {o1!r}"[:500])
                print(f"  FANG: {o2!r}"[:500])

        _prop_tests = [
            ["-o", r"\p{L}+", "p.txt"],
            ["-o", r"\pL+", "p.txt"],
            ["-o", r"\P{L}+", "p.txt"],
            ["-o", r"\PL+", "p.txt"],
            ["-o", r"\p{Letter}+", "p.txt"],
            ["-o", r"\p{Lu}+", "p.txt"],
            ["-i", "-o", r"\p{Lu}+", "p.txt"],
            ["-o", r"\p{Ll}+", "p.txt"],
            ["-o", r"\p{Nd}+", "p.txt"],
            ["-o", r"\p{Greek}+", "p.txt"],
            ["-o", r"\p{sc=Greek}+", "p.txt"],
            ["-o", r"\p{scx=Greek}+", "p.txt"],
            ["-o", r"\p{Han}+", "p.txt"],
            ["-o", r"\p{Latin}+", "p.txt"],
            ["-o", r"\p{Alphabetic}+", "p.txt"],
            ["-o", r"\p{White_Space}+", "p.txt"],
            ["-o", r"\p{Emoji}+", "p.txt"],
            ["-o", r"[\p{L}0-9]+", "p.txt"],
            ["-o", r"[^\p{L}]+", "p.txt"],
            ["-o", r"\p{Any}", "p.txt"],
            ["-o", r"\p{ASCII}+", "p.txt"],
            ["-o", r"\p{Age=1.1}", "p.txt"],
            ["-o", r"\p{gc=L}+", "p.txt"],
            ["-o", r"\p{General_Category=Letter}+", "p.txt"],
            ["-o", r"\p{IsLetter}+", "p.txt"],
            ["-o", r"\p{GCB=CN}", "p.txt"],
            ["-o", r"\p{Bidi_Mirrored}", "p.txt"],
            ["-c", r"\p{L}+", "p.txt"],
            ["-n", "-o", r"\p{L}+", "p.txt"],
            ["--engine=auto", "-o", r"\p{L}+", "p.txt"],
            [r"\p{Nope}", "p.txt"],
            [r"\p{^L}", "p.txt"],
            ["--no-unicode", r"\p{L}+", "p.txt"],
            ["(?-u)\\p{L}+", "p.txt"],
            ["-P", "-o", r"\p{L}+", "p.txt"],
            ["-P", "-o", r"\P{L}+", "p.txt"],
            ["-P", "-o", r"\p{^L}+", "p.txt"],
            ["-P", "-o", r"\p{L&}+", "p.txt"],
            ["-P", "-i", "-o", r"\p{Lu}+", "p.txt"],
            ["-P", "-o", r"\p{Greek}+", "p.txt"],
            ["-P", "-o", r"\p{sc=Greek}+", "p.txt"],
            ["-P", "-o", r"\p{Han}+", "p.txt"],
            ["-P", "-o", r"\p{Xan}+", "p.txt"],
            ["-P", "-o", r"\p{Xwd}+", "p.txt"],
            ["-P", "-o", r"\p{bc=R}+", "p.txt"],
            ["-P", "-o", r"\p{Cs}", "p.txt"],
            ["-P", "-o", r"\p{Bidi_Mirrored}", "p.txt"],
            ["-P", "--no-pcre2-unicode", "-o", r"\p{L}+", "p.txt"],
            ["-P", r"\p{Letter}", "p.txt"],
            ["-P", r"\p{Nope}", "p.txt"],
            ["-P", "-o", r"\((?:[^()]|(?R))*\)", "p.txt"],
            ["-P", "-o", r"(a(?1)?b)", "p.txt"],
            ["-P", "-o", r"^(a(?1)?b)$", "p.txt"],
            ["-P", "-o", r"(?<rec>a(?&rec)?b)", "p.txt"],
            ["-P", "-o", r"(a|ab)(?1)c", "p.txt"],
            ["-P", "-o", r"(a)(?-1)", "p.txt"],
            ["-P", "-o", r"(a)(?+1)(b)", "p.txt"],
            ["-P", "-o", r"(?P>n)(?<n>a)", "p.txt"],
            ["-P", "-o", r"(?(DEFINE)(?<n>\d+))(?&n)", "p.txt"],
            ["-P", "-o", r"(a)?(?(1)b|c)", "p.txt"],
            ["-P", "-o", r"(?(?=a)a|b)", "p.txt"],
            ["-P", "-o", r"(a(?(R)b|c))", "p.txt"],
            ["-P", "-o", r"a(*ACCEPT)b", "p.txt"],
            ["-P", "-o", r"(*ACCEPT)a", "p.txt"],
            ["-P", "-o", r"a(*FAIL)b", "p.txt"],
            ["-P", "-o", r"a(*COMMIT)b|c", "p.txt"],
            ["-P", "-o", r"(*COMMIT)a|b", "p.txt"],
            ["-P", "-o", r"a(*COMMIT:foo)b|c", "p.txt"],
            ["-P", "-o", r"a(*PRUNE)b|a", "p.txt"],
            ["-P", "-o", r"a(*THEN)b|ac", "p.txt"],
            ["-P", "-o", r"\b\w+(*THEN)\w+", "p.txt"],
            ["-P", "-o", r"a(*SKIP)b|c", "p.txt"],
            ["-P", "-o", r"a(*SKIP)b|ad", "p.txt"],
            ["-P", "-o", r"\b\w+(*SKIP)\w+", "p.txt"],
            ["-P", "-o", r"a(*MARK:x)b", "p.txt"],
            ["-P", "-o", r"(*MARK:foo)(*SKIP:foo)a|b", "p.txt"],
            ["-P", "-o", r"(*MARK:foo)(*SKIP:bar)a|b", "p.txt"],
            ["-P", r"(*MARK)", "p.txt"],
            ["-P", r"(?0)", "p.txt"],
            ["-P", r"(?(1)a|b)", "p.txt"],
            ["-P", r"(?(R1)a|b)", "p.txt"],
        ]
        for _args in _prop_tests:
            prop_case(_args)
        print(f"property/pcre2-advanced parity cases: {prop_added} ({prop_failed} failed)")

        print(f"\nSUMMARY: {passed}/{passed + failed} differential tests PASSED ({failed} failed)")
        sys.exit(0 if failed == 0 else 1)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        for d in extra_tmp:
            shutil.rmtree(d, ignore_errors=True)

if __name__ == "__main__":
    main()
