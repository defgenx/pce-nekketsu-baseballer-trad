#!/bin/sh
# Rebuild everything a release ships from tr/*.tsv: both disc images, both BPS patches and
# nekketsu-build (which embeds the patches). Needs the work/ folder of docs/NOTES.md
# ("Translation workflow"); run from anywhere.
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python

for t in tr/[0-9]*.tsv; do
    out=$($PY tools/check_tsv.py work/strings.json "$t" | tail -1)
    [ "$out" = "problems: 0" ] || { echo "$t: $out"; exit 1; }
    $PY tools/apply_tr.py work/strings.json "$t" > /dev/null
done
out=$($PY tools/check_layout.py work/strings.json | tail -1)
[ "$out" = "problems: 0" ] || { echo "layout: $out"; exit 1; }
out=$($PY tools/subs.py | tail -1)
[ "$out" = "0 problems" ] || { echo "subtitles: $out"; exit 1; }

unset SUBS_MAME # a test build must never become a patch
for lang in en fr; do
    $PY tools/build.py $lang work | tail -1
    $PY tools/mkbps.py work/game.bin work/game_$lang.bin \
        patches/nekketsu_legend_baseballer_$lang.bps --apply | tail -1
done
(cd tools/builder && cargo build --release --locked 2>&1 | tail -1)
echo "Done: patches/*.bps and tools/builder/target/release/nekketsu-build are up to date."
