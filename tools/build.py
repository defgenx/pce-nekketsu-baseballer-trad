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
import ovltext
import pairfont
import pairhook
import smallfont
import subs

SECTOR = 2048
PROGRAM_SECTOR, PROGRAM_BANK = 34, 0x68   # banks 0x68-0x73 load from sectors 34-81


def bank_offset(bank, off):
    return (PROGRAM_SECTOR + (bank - PROGRAM_BANK) * 4) * SECTOR + off


def put(iso, at, data):
    iso[at:at + len(data)] = data


def quiz_record(old, s, lang, font):
    lines = s[lang].split('\n')
    if len(lines) > 3:
        raise ValueError('%d: more than three lines' % s['id'])
    rec = bytearray(old)
    for k in range(3):
        text = lines[k] if k < len(lines) else ''
        if len(text) > QUIZ_WIDTH:
            raise ValueError('%d: line %d longer than %d' % (s['id'], k + 1, QUIZ_WIDTH))
        body = font.encode_line(text.ljust(QUIZ_WIDTH))
        assert len(body) == QUIZ_WIDTH
        rec[32 * k + 2:32 * k + 2 + QUIZ_WIDTH] = body
    return bytes(rec)


QUIZ_WIDTH = 28     # 14 words, two characters each


# Menu cursor (UI tile 0x202): the game's 7-row arrow, and a 5-row one for tile rows 0-4,
# level with the Latin text. Rows are colour-2 masks on colour 3; see docs/NOTES.md "Pair font".
SMALLFONT_COPIES = [74, 98, 586, 15116]
CURSOR_OLD = [0x40, 0x70, 0x7C, 0x7E, 0x7C, 0x70, 0x40, 0x00]
CURSOR_NEW = [0x40, 0x70, 0x7C, 0x70, 0x40, 0x00, 0x00, 0x00]


def cursor_tile(mask):
    planes01 = b''.join(bytes([0xFF ^ m, 0xFF]) for m in mask)
    return planes01 + bytes(16)


def cursor_tiles(iso):
    old, new = cursor_tile(CURSOR_OLD), cursor_tile(CURSOR_NEW)
    n, at = 0, iso.find(old)
    while at >= 0:
        put(iso, at, new)
        n += 1
        at = iso.find(old, at + 32)
    if n != 5:
        raise ValueError('expected 5 cursor tiles, found %d' % n)
    return n


def smallfont_tiles(iso):
    """Write the Latin glyphs into each sector that starts with the sector-74 font.
    Sector 1590 shares only its first codes (a picture fills the kana slots): left alone."""
    n = 0x97 * 32
    at0 = smallfont.FONT_SECTOR * SECTOR
    old = bytes(iso[at0:at0 + n])
    new = smallfont.build_tiles(old)
    found = [s for s in range(len(iso) // SECTOR) if iso[s * SECTOR:s * SECTOR + n] == old]
    if found != SMALLFONT_COPIES:
        raise ValueError('small-font copies moved: %s' % found)
    for s in found:
        put(iso, s * SECTOR, new)
    return len(found)


def build(iso, strings, lang):
    orig_iso = bytes(iso)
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
        if info['tail']:    # the FF tail is not proven free during battles
            raise OverflowError('commentary uses %d tail bytes; shorten it' % info['tail'])
        put(iso, at, data)
        report['commentary'] = info
    except OverflowError as e:
        if not os.environ.get('PARTIAL'):   # test builds only
            raise
        report['commentary'] = 'SKIPPED: %s' % e

    # Name bank: small-font and SJIS item/skill/player names.
    at = nameinsert.BANK_SECTOR * SECTOR
    put(iso, at, nameinsert.build(bytes(iso[at:at + 0x2000]), strings, lang, font))

    # Quiz: 98-byte records, three lines of 14 words after a 2-byte header each.
    for s in strings:
        if s['fmt'] in ('quiz', 'quiz_a') and s[lang]:
            put(iso, s['abs'], quiz_record(bytes(iso[s['abs']:s['abs'] + 98]), s, lang, font))

    # Menus, overlay messages, half-width labels, bat names, battle menus (in place).
    for at, data in ovltext.build_inplace(bytes(orig_iso), strings, lang, font).items():
        put(iso, at, data)

    # Small-font tiles, in every copy of the font (the battle loads its own).
    report['small-font copies'] = smallfont_tiles(iso)

    # Menu cursor tile, in every copy of the UI tile set.
    report['cursor tiles'] = cursor_tiles(iso)

    # Pair-font hook, glyph planes and pair table (last: needs every pair).
    for (bank, off), data in pairhook.build(font).items():
        put(iso, bank_offset(bank, off), data)
    report['pair codes'] = len(font.table()) // 2

    # Cutscene subtitles (checks its targets are still free, so it runs after the rest).
    patches, sub_report = subs.build(bytes(iso), lang)
    for at, data in patches.items():
        put(iso, at, data)
    report.update(sub_report)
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
