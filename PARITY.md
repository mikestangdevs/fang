# Feature Parity Matrix: `fang 0.2.2` vs `ripgrep 16.0.0`

Capability comparison between `fang 0.2.2` (written in Rattle) and `ripgrep 16.0.0`. "1:1 verified" means covered by `tests/diff_test.py`, which passes **8,766/8,766** against `rg 16.0.0`.

| Category | Feature / Flag | `rg 16.0.0` | `fang 0.2.2` | Notes |
|---|---|---:|---:|---|
| **Pattern Matching** | Literal search (`-F`, `--fixed-strings`) | Yes | **Yes** | AVX2 pair/triple byte prefilters + adaptive 3-byte upgrade |
| | Regex engine (Lazy DFA + PikeVM) | Yes | **Yes** | Byte-class Lazy DFA (512-state cache), `.`, `[...]`, `[^...]`, `\d\w\s`, `\b\B^$\A\z`, `\| * + ? {m,n}`, lazy `*?`, `(?i)`, groups & named groups |
| | Multi-pattern (`-e/--regexp`, `-f/--file`) | Yes | **Yes** | True 256-bit AVX2 16-bucket Fat Teddy (2B/3B/4B fingerprints, 2x unrolled in-loop bucket verification, fingerprint-clustered buckets) + Slim Teddy + DFA/NFA fallback |
| | Case modes (`-i`, `-s`, `-S/--smart-case`) | Yes | **Yes** | Full Unicode case folding (2,938 codepoints) + AVX2 prefilters; 1:1 verified |
| | Unicode `\w`, `\b`, `\d`, `\s`, `-w`, `-x` | Yes | **Yes** | 100% parity across all 1,112,064 Unicode scalar values (`--unicode` / `--no-unicode`); 1,255 Unicode diff tests passing |
| | Multiline (`-U/--multiline`, `--multiline-dotall`) | Yes | **Yes** | Whole-file multiline matching |
| | Replacements (`-r/--replace`) | Yes | **Yes** | `$0`, `$1..$9`, `$name`, `${name}`, `$$` |
| | PCRE2 engine (`-P/--pcre2`, `--engine=pcre2\|auto`, `--auto-hybrid-regex`, `--pcre2-unicode`, `--pcre2-version`) | Yes | **Yes** | Pure-Rattle PCRE2 bytecode VM with lookahead, lookbehind, numbered/named backreferences, atomic groups, possessive quantifiers, `\K`, recursive subpatterns (`(?R)`, `(?1)`, `(?&name)`), conditional groups, backtracking verbs, and SIMD prefilter acceleration |
| | Unicode property classes (`\p{...}`, `\P{...}`) | Yes | **Yes** | Default-engine and PCRE2 property escapes, including `\p{L}`, scripts, `\p{scx=...}`, and negated `\P{...}` forms, verified against `rg 16.0.0` |
| **Directory & Ignore** | `.gitignore`, `.ignore`, `.rgignore`, `.git/info/exclude`, global git ignore | Yes | **Yes** | Negations (`!`), anchored (`/`), dir-only (`foo/`), `**`, nested repos |
| | `.fgignore` | No | **Yes** | fang's own ignore file (highest precedence over `.rgignore`, `.ignore`, `.gitignore`) |
| | Hidden files (`-.`/`--hidden`) & unrestricted (`-u`, `-uu`, `-uuu`) | Yes | **Yes** | 1:1 verified |
| | Globs (`-g/--glob`, `--iglob`) & file types (`-t`, `-T`, `--type-add`, `--type-list`) | Yes | **Yes** | 38 built-in types including `rattle` (`*.rt`, `*.antt`) |
| | Binary file skipping (`-a/--text`, `--binary`, `--no-binary`) | Yes | **Yes** | Full-file SIMD NUL scan matching `rg 16.0.0` across implicit recursive quit, explicit mmap, stdin/`--binary`, and `--json` `binary_offset` / stats (2,952 binary diff tests) |
| | Symlinks (`-L/--follow`) and depth (`-d/--max-depth`) | Yes | **Yes** | `(st_dev, st_ino)` cycle detection, broken-symlink & permission error reporting (exit 2) |
| | Compressed archives (`-z/--search-zip`, `--no-search-zip`) | Yes | **Yes** | Pure-Rattle in-process decoders for `.gz`, `.bz2`, `.zst`, `.xz`, `.lzma`, `.br`, `.lz4`, `.Z` with full CRC/xxHash checksum verification and zero external CLI dependencies (1,022 diff tests) |
| **Encoding & BOM** | UTF-8 BOM at start of file | Stripped | **Stripped** | Leading `EF BB BF` is removed; byte offsets and `--json` offsets match `rg` |
| | UTF-16 LE/BE BOM auto-transcoding | Yes | **Yes** | Automatic UTF-16 LE/BE BOM detection and transcoding matching `rg 16.0.0` (1,840 diff tests) |
| **Output & Editors** | Line numbers (`-n`, `-N`), filename (`-H`, `-I`) | Yes | **Yes** | TTY-aware defaults; single-pass parallel `-n` |
| | Counts (`-c`, `--count-matches`), paths (`-l`, `--files-without-match`, `--files`) | Yes | **Yes** | 1:1 verified |
| | Context lines (`-A`, `-B`, `-C`) | Yes | **Yes** | Overlap merging, `-` markers, `--` group separators |
| | Invert (`-v`), only-matching (`-o`), max-count (`-m`), quiet (`-q`) | Yes | **Yes** | 1:1 verified (including `-m 0`, parallel `-v`/`-o`) |
| | `--json` (NDJSON), `--vimgrep`, `--column`, `-b/--byte-offset` | Yes | **Yes** | `rg --json` record types (`begin/match/context/end/summary`) including `binary_offset` |
| | `--color`, `--heading/--no-heading`, `-0/--null`, `--stats`, `--sort/--sortr` (`path`, `modified`, `accessed`, `created`), `--max-columns`, `--max-columns-preview`, `--no-follow`, `-E/--encoding` | Yes | **Yes** | 1:1 verified |
| | Stdin search (piped stdin or `-`) | Yes | **Yes** | Detects piped stdin; full EOF loop on pipes |
| | Path display when searching `.` | `./file` | **`./file`** | 1:1 byte-for-byte parity with `rg 16.0.0` (159 path-prefix diff tests) |
| **Performance & Safety** | Parallel directory walk | Yes | **Yes** | `openat(dir_fd, name)` + `getdents64` + per-worker `CLONE_FILES` unsharing |
| | Parallel single large file search | No (single-threaded) | **Yes** | `pread64` newline-aligned splitting across cores (256 KiB L2-hot buffers) |
| | Formally proved panic-free core kernel | No | **Yes** | 19 core functions proved `#![total]` by AnTT in `kernel/` |
