# Feature Parity Matrix: `fang 0.1.0` vs `ripgrep 16.0.0`

Capability comparison between `fang 0.1.0` (written in Rattle) and `ripgrep 16.0.0`. "1:1 verified" means covered by `tests/diff_test.py`, which passes **193/193** against `rg 16.0.0`.

| Category | Feature / Flag | `rg 16.0.0` | `fang 0.1.0` | Notes |
|---|---|---:|---:|---|
| **Pattern Matching** | Literal search (`-F`, `--fixed-strings`) | Yes | **Yes** | AVX2 pair/triple byte prefilters + adaptive 3-byte upgrade |
| | Regex engine (Lazy DFA + PikeVM) | Yes | **Yes** | Byte-class Lazy DFA (512-state cache), `.`, `[...]`, `[^...]`, `\d\w\s`, `\b\B^$\A\z`, `\| * + ? {m,n}`, lazy `*?`, `(?i)`, groups & named groups |
| | Multi-pattern (`-e/--regexp`, `-f/--file`) | Yes | **Yes** | Teddy-style SIMD multi-literal fast path + DFA/NFA fallback |
| | Case modes (`-i`, `-s`, `-S/--smart-case`) | Yes | **Yes** | AVX2 case-insensitive pair/triple prefilters (ASCII case folding) |
| | Word and line match (`-w`, `-x`) | Yes | **Yes** | ASCII word boundaries. Bytes >= 128 count as word bytes, so Unicode punctuation next to a word can differ from `rg` |
| | Multiline (`-U/--multiline`, `--multiline-dotall`) | Yes | **Yes** | Whole-file multiline matching |
| | Replacements (`-r/--replace`) | Yes | **Yes** | `$0`, `$1..$9`, `$name`, `${name}`, `$$` |
| | PCRE2 engine (`-P`: lookaround, backrefs) | Yes | No | Not implemented (linear-time engine only) |
| | Full Unicode property classes (`\p{...}`) | Yes | Partial | UTF-8 safe & invalid-UTF-8 tolerant; `\w/\d/\s` and `-i` are ASCII-focused |
| **Directory & Ignore** | `.gitignore`, `.ignore`, `.rgignore`, `.git/info/exclude`, global git ignore | Yes | **Yes** | `.gitignore` only inside git repos (`require_git`), same as `rg` |
| | `.fgignore` (fang-specific, highest precedence) | No | **Yes** | Order: `.gitignore` < `.ignore` < `.rgignore` < `.fgignore`; always loaded, even outside git repos |
| | Parent ignore files above the search root | Yes | **Yes** | Walks up to enclosing git repo / filesystem root, outer to inner; 1:1 verified |
| | Nested git repos | Yes | **Yes** | Entering a subdirectory with its own `.git` drops inherited outer `.gitignore` / exclude rules |
| | Negation (`!`), `**/`, trailing `/`, leading `/`, `[a-z]` | Yes | **Yes** | 1:1 verified |
| | Unrestricted levels (`-u`, `-uu`, `-uuu`) | Yes | **Yes** | `-u` no-ignore, `-uu` +hidden, `-uuu` +binary |
| | Hidden and binary handling (`--hidden/-.`, `-a/--text`) | Yes | **Yes** | NUL check on first 8 KiB (vs `rg` full-buffer NUL check); explicit binary notice matches `rg` |
| | Globs (`-g/--glob`, `--iglob`) | Yes | **Yes** | Positive include + `!` exclude globs |
| | File types (`-t`, `-T`, `--type-list`, `--type-add`) | Yes | **Yes** | Built-in types including `rattle` (`*.rt`, `*.antt`). A `-t` include searches matching hidden files, but not hidden directories, and does not override `.gitignore` |
| | Symlinks (`-L/--follow`) and depth (`-d/--max-depth`) | Yes | **Yes** | `(st_dev, st_ino)` cycle detection, broken-symlink & permission error reporting (exit 2) |
| | Compressed archives (`-z/--search-zip`) | Yes | No | Not implemented |
| **Output & Editors** | Line numbers (`-n`, `-N`), filename (`-H`, `-I`) | Yes | **Yes** | TTY-aware defaults; single-pass parallel `-n` |
| | Counts (`-c`, `--count-matches`), paths (`-l`, `--files-without-match`, `--files`) | Yes | **Yes** | 1:1 verified |
| | Context lines (`-A`, `-B`, `-C`) | Yes | **Yes** | Overlap merging, `-` markers, `--` group separators |
| | Invert (`-v`), only-matching (`-o`), max-count (`-m`), quiet (`-q`) | Yes | **Yes** | 1:1 verified (including `-m 0`, parallel `-v`/`-o`) |
| | `--json` (NDJSON), `--vimgrep`, `--column`, `-b/--byte-offset` | Yes | **Yes** | `rg --json` record types (`begin/match/context/end/summary`) |
| | `--color`, `--heading/--no-heading`, `-0/--null`, `--stats`, `--sort/--sortr` (`path`, `modified`, `accessed`, `created`), `--max-columns`, `--max-columns-preview`, `--no-follow`, `-E/--encoding` | Yes | **Yes** | 1:1 verified |
| | Stdin search (piped stdin or `-`) | Yes | **Yes** | Detects piped stdin; full EOF loop on pipes |
| | Path display when searching `.` | `./file` | `file` | Display difference only |
| **Performance & Safety** | Parallel directory walk | Yes | **Yes** | `openat(dir_fd, name)` + `getdents64` + per-worker `CLONE_FILES` unsharing |
| | Parallel single large file search | No (single-threaded) | **Yes** | `pread64` newline-aligned splitting across cores (256 KiB L2-hot buffers) |
| | Formally proved panic-free core kernel | No | **Yes** | 19 core functions proved `#![total]` by AnTT in `kernel/` |

| **Output** | UTF-8 BOM at start of file | Stripped | Stripped | Leading EF BB BF is removed; byte offsets and `--json` offsets match `rg` |
