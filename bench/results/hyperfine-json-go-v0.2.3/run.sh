#!/bin/bash
set -u
OUT=/workspace/fang-023-chart/go-rerun
cd /workspace/instantgrep-bench/corpus/go
RG=/workspace/fang-bench/bin/rg; F=/tmp/fang-main023/fang; IG=/workspace/instantgrep-bench/instantgrep/instantgrep-daemon
{
echo "hyperfine $(hyperfine --version | awk '{print $2}'): golang/go, fang 0.2.3 vs ripgrep 16.0.0 vs instantgrep v0.0.7"
echo "date: $(date '+%Y-%m-%d %H:%M %Z')"
echo "fang binary: $F  sha256 $(sha256sum $F | cut -d' ' -f1)  reports $($F --version)"
echo "ripgrep: $RG $($RG --version | head -1)"
echo "instantgrep: $IG  repo commit $(git -C /workspace/instantgrep-bench/instantgrep rev-parse HEAD) ($(git -C /workspace/instantgrep-bench/instantgrep describe --tags))"
echo "corpus: golang/go $(git rev-parse HEAD), $(git ls-files | wc -l) tracked files, commands run inside the checkout with path '.'"
echo "index: .instantgrep $(du -sh .instantgrep | cut -f1) on disk, files dated $(stat -c %y .instantgrep/files.dat)"
echo "settings: hyperfine --warmup 3 --runs 7, warm cache, stdout discarded by hyperfine default"
echo "tables use medians of the 7 per-run wall-clock times and median memory_peak_resident"
echo "load before: $(cat /proc/loadavg)"
} > $OUT/go-v0.2.3-hyperfine.txt
run(){ n=$1; shift; echo; echo "===== $n ====="; hyperfine --warmup 3 --runs 7 --export-json $OUT/$n.json "$@"; }
{
run go-rare "'$RG' -n -e gogo ." "'$F' -n -e gogo ." "'$IG' gogo ."
run go-common "'$RG' -n -e runtime ." "'$F' -n -e runtime ." "'$IG' runtime ."
run go-ci "'$RG' -n -i -e runtime ." "'$F' -n -i -e runtime ." "'$IG' -i runtime ."
run go-alt "'$RG' -n -e 'gogo|goready|gosched' ." "'$F' -n -e 'gogo|goready|gosched' ."
echo; echo "load after: $(cat /proc/loadavg)"; echo "finished: $(date '+%Y-%m-%d %H:%M %Z')"
} >> $OUT/go-v0.2.3-hyperfine.txt 2>&1
echo done
