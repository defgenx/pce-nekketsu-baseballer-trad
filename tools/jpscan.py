#!/usr/bin/env python3
"""List Japanese text a build leaves untouched. Usage: jpscan.py LANG [WORK] [MIN]

Builds LANG in memory from WORK/track2.iso and WORK/strings.json, then prints every run of
at least MIN (default 6) Shift-JIS characters, LE or BE, mostly kana, that is still
byte-identical. Leftovers already shown to be dead are skipped: see docs/NOTES.md
"Leftovers" (the old bytes of rebuilt map message areas, script banks whose message
table is empty, and the LEFTOVER sectors below).
"""
import collections, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, mapinsert, mapscript

SECTOR = 2048
# Sectors of other builds' data, in no file table (docs/NOTES.md, "Leftovers").
LEFTOVER = [(0, 2), (19, 21), (30, 31), (4404, 4425), (4804, 5028), (7682, 7685)]


def text_word(w):
    lo = w & 0xFF
    return 0x40 <= lo <= 0xFC and lo != 0x7F and (
        0x81 <= w >> 8 <= 0x83 or 0x88 <= w >> 8 <= 0x9F or 0xE0 <= w >> 8 <= 0xEA)


def kana(w):
    return 0x829F <= w <= 0x82F1 or 0x8340 <= w <= 0x8396


def runs(jp, iso, n_min):
    out = []
    for order in ('le', 'be'):
        for par in (0, 1):
            start, n, k = None, 0, 0
            for i in range(par, len(jp) - 1, 2):
                w = jp[i + 1] << 8 | jp[i] if order == 'le' else jp[i] << 8 | jp[i + 1]
                if text_word(w):
                    if start is None:
                        start, n, k = i, 0, 0
                    n += 1
                    k += kana(w)
                    continue
                if start is not None and n >= n_min and 2 * k >= n and jp[start:i] == iso[start:i]:
                    out.append((start, i, order))
                start = None
    return out


def dead_areas(jp):
    out = []
    for sec in mapscript.find_banks(jp):
        at = sec * SECTOR
        tb = mapscript.table(jp[at:at + mapscript.BANK])
        if tb is None:
            continue
        if not any(p is not None for p in tb[1]):
            out.append((at, at + 2 * mapscript.BANK))
            continue
        first, avail = mapinsert.room(jp[at:at + 2 * mapscript.BANK])
        out.append((at + first - mapscript.ORG, at + first - mapscript.ORG + avail))
    out += [(a * SECTOR, (b + 1) * SECTOR) for a, b in LEFTOVER]
    return out


def show(jp, a, b, order):
    w = jp[a:b]
    if order == 'le':
        w = bytes(x for k in range(0, len(w) - 1, 2) for x in (w[k + 1], w[k]))
    return w.decode('cp932', 'replace')


def main():
    lang = sys.argv[1]
    work = sys.argv[2] if len(sys.argv) > 2 else 'work'
    n_min = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    jp = open(os.path.join(work, 'track2.iso'), 'rb').read()
    iso = bytearray(jp)
    build.build(iso, json.load(open(os.path.join(work, 'strings.json'))), lang)
    dead = dead_areas(jp)
    left = [r for r in runs(jp, iso, n_min) if not any(lo <= r[0] < hi for lo, hi in dead)]
    by = collections.defaultdict(list)
    for r in sorted(left):
        by[r[0] // SECTOR].append(r)
    for sec in sorted(by):
        for a, b, order in by[sec]:
            print('%6d +%#05x %s %3d %s' % (sec, a % SECTOR, order, (b - a) // 2, show(jp, a, b, order)[:40]))
    print('%d runs in %d sectors' % (len(left), len(by)))


if __name__ == '__main__':
    main()
