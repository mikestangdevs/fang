#!/usr/bin/env bash
# hyperfine --warmup 3 --runs 7, warm cache, stdout -> /dev/null (hyperfine default)
set -u
# usage: run_bench.sh BENCH_DIR OUT_DIR   (BENCH_DIR holds corpora/big.txt and vscode/)
BENCH_DIR=$(cd "${1:?bench dir}" && pwd)
OUT_DIR=${2:?out dir}
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT_DIR"
RG_BIN=${RG_BIN:-rg}
FANG_BIN=${FANG_BIN:-$HERE/../../../fang}
FANG_BIN=$(cd "$(dirname "$FANG_BIN")" && pwd)/$(basename "$FANG_BIN")
python3 - <<PY > "$OUT_DIR/cases.tsv"
import sys; sys.path.insert(0, '$HERE')
from cases import CASES
for cid, d, args in CASES: print(cid, d, args, sep='\t')
PY
while IFS=$'\t' read -r cid d args; do
  echo "### $cid ($d) $args"
  ( cd "$BENCH_DIR/$d" && hyperfine --warmup 3 --runs 7 \
      --export-json "$OUT_DIR/$cid.json" \
      --export-markdown "$OUT_DIR/$cid.md" \
      -n rg "$RG_BIN $args" \
      -n fang "$FANG_BIN $args" ) 2>&1
done < "$OUT_DIR/cases.tsv"
echo ALLDONE
