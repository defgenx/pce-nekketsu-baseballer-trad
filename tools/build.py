#!/usr/bin/env python3
"""Build a translated disc image.

Usage: build.py LANG WORKDIR   (LANG en or fr; WORKDIR holds game.bin, game.cue,
track2.iso and strings.json with translations applied)

Writes WORKDIR/game_LANG.bin and .cue (only data-track sectors that changed differ
from game.bin). Every pair-font text is encoded before the hook data is built, because
the pair table holds exactly the pairs the texts use.
"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cmsginsert
import disc
import mapinsert
import mapscript
import nameinsert
import pairfont
import pairhook
import smallfont

SECTOR = 2048
PROGRAM_SECTOR, PROGRAM_BANK = 34, 0x68   # banks 0x68-0x73 load from sectors 34-81


def bank_offset(bank, off):
    return (PROGRAM_SECTOR + (bank - PROGRAM_BANK) * 4) * SECTOR + off


def put(iso, at, data):
    iso[at:at + len(data)] = data


def build(iso, strings, lang):
    font = pairfont.PairFont()
    report = {}

    # Map scripts: one rebuild per script bank (with the 8 KB after it).
    by_sector = {}
    for s in strings:
        if s['fmt'] == 'map' and s[lang]:
            by_sector.setdefault(s['sector'], {})[s['addr']] = s[lang]
    for sec in mapscript.find_banks(bytes(iso)):
        texts = by_sector.get(sec)
        if not texts:
            continue
        at = sec * SECTOR
        put(iso, at, mapinsert.build(bytes(iso[at:at + 0x4000]), texts, font))
    report['map banks'] = len(by_sector)

    # Commentary, its dictionary and the enemy/boss name tables.
    at = cmsginsert.FILE_SECTOR * SECTOR
    try:
        data, info = cmsginsert.build(bytes(iso[at:at + 0x2000]), strings, lang, font)
        put(iso, at, data)
        report['commentary'] = info
    except OverflowError as e:
        if not os.environ.get('PARTIAL'):   # test builds only
            raise
        report['commentary'] = 'SKIPPED: %s' % e

    # Name bank: small-font and SJIS item/skill/player names.
    at = nameinsert.BANK_SECTOR * SECTOR
    put(iso, at, nameinsert.build(bytes(iso[at:at + 0x2000]), strings, lang, font))

    # Small-font tiles.
    at = smallfont.FONT_SECTOR * SECTOR
    n = 0x97 * 32
    put(iso, at, smallfont.build_tiles(bytes(iso[at:at + n])))

    # Pair-font hook, glyph planes and pair table (last: needs every pair).
    for (bank, off), data in pairhook.build(font).items():
        put(iso, bank_offset(bank, off), data)
    report['pair codes'] = len(font.table()) // 2
    return report


def main():
    lang, work = sys.argv[1], sys.argv[2]
    orig = open(os.path.join(work, 'track2.iso'), 'rb').read()
    strings = json.load(open(os.path.join(work, 'strings.json')))
    iso = bytearray(orig)
    print(build(iso, strings, lang))
    changed = {n: bytes(iso[n * SECTOR:(n + 1) * SECTOR])
               for n in range(len(orig) // SECTOR)
               if iso[n * SECTOR:(n + 1) * SECTOR] != orig[n * SECTOR:(n + 1) * SECTOR]}
    out = os.path.join(work, 'game_%s.bin' % lang)
    shutil.copyfile(os.path.join(work, 'game.bin'), out)
    with open(out, 'r+b') as f:
        disc.patch_bin(f, changed)
    cue = open(os.path.join(work, 'game.cue')).read().replace('"game.bin"', '"game_%s.bin"' % lang)
    open(os.path.join(work, 'game_%s.cue' % lang), 'w').write(cue)
    print('%d sectors changed -> %s' % (len(changed), out))


if __name__ == '__main__':
    main()
