#!/usr/bin/env python3
"""Check one translation TSV before merging: layout, character set and map bank room.

Usage: check_tsv.py work/strings.json tr/X.tsv
Map banks are sized with every message of the bank: untranslated ones count at their
JP size. A bank over budget needs shorter wording.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mapinsert  # noqa: E402
import mapwrap  # noqa: E402
import nameinsert  # noqa: E402
import smallfont  # noqa: E402
import pairfont  # noqa: E402
import ovltext  # noqa: E402


def name_problems(s, text):
    out = []
    if nameinsert.cells(text) > nameinsert.limit(s):
        out.append(f'{nameinsert.cells(text)} cells, limit {nameinsert.limit(s)}')
    codes = re.findall(r'\{[0-9A-F]{2}\}', s['jp'])
    if s['fmt'] == 'small' and re.findall(r'\{[0-9A-F]{2}\}', text) != codes:
        out.append(f'codes {codes} must stay, in order')
    if s['fmt'] == 'sjtab' and '{' in text:
        out.append('no {..} codes in name tables')
    return out


INPLACE = ('le', 'msg', 'hw', 'lefix', 'bmenu')
SLOT_CHARS = 16     # widest slot content (a bat name), for line widths


def main():
    strings = json.load(open(sys.argv[1]))
    by_id = {s['id']: s for s in strings}
    tr, bad = {}, 0
    for n, line in enumerate(open(sys.argv[2], encoding='utf-8'), 1):
        line = line.rstrip('\n')
        if not line or line.startswith('#'):
            continue
        parts = line.split('\t')
        if len(parts) != 3:
            print(f'line {n}: {len(parts)} fields, need 3')
            bad += 1
            continue
        sid, en, fr = int(parts[0]), parts[1], parts[2]
        if sid in tr:
            print(f'line {n}: id {sid} twice')
            bad += 1
        tr[sid] = (en, fr)
    banks = set()
    font, inv = pairfont.PairFont(), None
    if any(by_id[i]['fmt'] in INPLACE for i in tr):
        iso = open(os.path.join(os.path.dirname(sys.argv[1]), 'track2.iso'), 'rb').read()
        inv = ovltext.hw_inverse(iso)
    for sid, (en, fr) in tr.items():
        s = by_id[sid]
        for lang, text in (('en', en), ('fr', fr)):
            if s['fmt'] == 'map':
                banks.add(s['sector'])
                for p in mapwrap.problems(s['jp'], text):
                    print(f'{sid} {lang}: {p}')
                    bad += 1
            if s['fmt'] in ('small', 'sjtab') and text:
                for p in name_problems(s, text):
                    print(f'{sid} {lang}: {p}')
                    bad += 1
            if s['fmt'] in INPLACE and text:
                probs = ovltext.width_problems(s, text) + ovltext.encode_problems(s, text, font, inv)
                if s['fmt'] == 'msg':
                    probs += mapwrap.problems(s['jp'].replace('{SLOT}', ''),
                                              text.replace('{SLOT}', ' ' * SLOT_CHARS))
                for p in probs:
                    print(f'{sid} {lang}: {p}')
                    bad += 1
            plain = re.sub(r'\{[^}]*\}', '', text).replace('\\n', '')
            charset = (smallfont.latin_codes() if s['fmt'] in ('small', 'hw')
                       else pairfont.CHARSET)
            odd = sorted(set(c for c in plain if c not in charset))
            if odd:
                print(f'{sid} {lang}: characters outside the font: {odd}')
                bad += 1
    if banks:
        iso = open(os.path.join(os.path.dirname(sys.argv[1]), 'track2.iso'), 'rb').read()
    for sec in sorted(banks):
        first, avail = mapinsert.room(iso[sec * 2048:sec * 2048 + 0x4000])
        msgs = [s for s in strings if s['fmt'] == 'map' and s['sector'] == sec]
        for k, lang in enumerate(('en', 'fr')):
            need = sum(mapinsert.size(tr[s['id']][k]) if s['id'] in tr else s['cap']
                       for s in msgs)
            flag = 'OVER' if need > avail else 'ok'
            if need > avail:
                bad += 1
            print(f'bank {sec} {lang}: {need}/{avail} bytes {flag}')
    print('problems:', bad)


if __name__ == '__main__':
    main()
