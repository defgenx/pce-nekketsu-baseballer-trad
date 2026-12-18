#!/usr/bin/env python3
"""Build work/strings.json: every known text string, with its format and disc location.

Usage: extract_all.py track2.iso OUT.json
Formats are described in docs/NOTES.md ("Text formats").
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SECTOR = 2048


def sjis_le(words):
    out = []
    for k in range(0, len(words) - 1, 2):
        lo, hi = words[k], words[k + 1]
        try:
            out.append(bytes([hi, lo]).decode('cp932'))
        except UnicodeDecodeError:
            out.append('{%02X%02X}' % (hi, lo))
    return ''.join(out)


def le_string(d, i):
    """Read LE words until 0000; return (end, text)."""
    j = i
    while not (d[j] == 0 and d[j + 1] == 0):
        j += 2
    return j + 2, sjis_le(d[i:j])


def fmt1_menus(d):
    """16-bit LE strings in the main block (sectors 34-81)."""
    out = []
    spots = [(66, 0x611), (66, 0x629), (41, 0x091), (41, 0x148), (41, 0x14E)]
    for sec, off in spots:
        a = sec * SECTOR + off
        end, text = le_string(d, a)
        r = {'fmt': 'le', 'abs': a, 'cap': end - a - 2, 'jp': text}
        if (sec, off) == (41, 0x091):
            r['exact'] = True   # prefix of the manga-exchange slot message
        out.append(r)
    return out


def fmt2_dictionary(d):
    """Commentary dictionary: pointer table at $889C in the file at sector 566 ($8000)."""
    base = 566 * SECTOR
    tab = base + 0x89C
    ptrs = [d[tab + 2 * k] | d[tab + 2 * k + 1] << 8 for k in range(0x64)]
    out = []
    for k in range(0x63):
        a = base + ptrs[k] - 0x8000
        b = base + ptrs[k + 1] - 0x8000
        if b <= a:
            continue
        out.append({'fmt': 'dict', 'abs': a, 'cap': b - a, 'index': k,
                    'jp': sjis_le(d[a:b])})
    return out


def fmt3_lab(d):
    """Big-endian lab script, sectors 19-21, FD FF-terminated messages."""
    a = 19 * SECTOR + 0x7EF
    end = 21 * SECTOR + 0x220
    out = []
    i = a
    while i < end:
        j = d.find(b'\xfd\xff', i, end)
        if j < 0:
            break
        raw = d[i:j]
        text, k = [], 0
        while k < len(raw):
            x = raw[k]
            if (0x81 <= x <= 0x9F or 0xE0 <= x <= 0xEA) and k + 1 < len(raw):
                try:
                    text.append(raw[k:k + 2].decode('cp932'))
                    k += 2
                    continue
                except UnicodeDecodeError:
                    pass
            text.append('{%02X}' % x)
            k += 1
        s = ''.join(text)
        if any('\u3040' <= ch <= '\u9fff' for ch in s):
            out.append({'fmt': 'be', 'abs': i, 'cap': j - i, 'jp': s})
        i = j + 2
    return out


def quiz_records(d, table, fmt):
    """50 fixed 98-byte records: 3 lines of `01 nn` + 14 LE words + 0000."""
    base = 574 * SECTOR  # file loaded at $A000
    out = []
    for q in range(50):
        ptr = d[table + 2 * q] | d[table + 2 * q + 1] << 8
        a = base + ptr - 0xA000
        lines = []
        p = a
        for _ in range(3):
            p += 2
            end, text = le_string(d, p)
            lines.append(text)
            p = end
        out.append({'fmt': fmt, 'abs': a, 'cap': 98, 'index': q,
                    'jp': '\n'.join(lines)})
    return out


def fmt4_quiz(d):
    """Quiz questions (pointer table at $A00A) and answer choices ($B392)."""
    base = 574 * SECTOR
    return (quiz_records(d, base + 0x0A, 'quiz') +
            quiz_records(d, base + 0xB392 - 0xA000, 'quiz_a'))


CMD_SLOTS = {0x80: '', 0x81: '{NAME}', 0x82: '{TEAM}', 0x83: '{THING}', 0x84: '{NUM}',
             0x85: '{FOE_TEAM}', 0x86: '{NUM2}', 0x87: '{C7}', 0x88: '{C8}'}


def fmt2_messages(d):
    """Commentary messages: 50 pointers at $8675 (sector 566 file, $8000).

    Bytes < 0x80 are dictionary indices, 0x8n insert a value (CMD_SLOTS), FD wait,
    FE end of message. The JP column shows dictionary words between ⟨⟩.
    """
    base = 566 * SECTOR
    tab = base + 0x675
    words = {s['index']: s['jp'] for s in fmt2_dictionary(d)}
    out = []
    for k in range(50):
        a = base + (d[tab + 2 * k] | d[tab + 2 * k + 1] << 8) - 0x8000
        parts, i = [], a
        while d[i] != 0xFE:
            c = d[i]
            if c == 0xFD:
                parts.append('{FD}')
            elif c & 0x80:
                parts.append(CMD_SLOTS.get(c, '{%02X}' % c))
            else:
                parts.append('⟨%s⟩' % words.get(c, '#%02X' % c))
            i += 1
        out.append({'fmt': 'cmsg', 'abs': a, 'cap': i + 1 - a, 'index': k,
                    'jp': ''.join(parts)})
    return out


OVERLAY_LABELS = [
    0x11DD54, 0x11DD59, 0x11DD5E, 0x11DD61, 0x11DD66, 0x11DEBA, 0x11DEC8, 0x11DED6,
    0x11E02D, 0x11E035, 0x11E1A7, 0x11E242, 0x11E247, 0x11E455, 0x11E45A, 0x11E5FB,
    0x11E600, 0x11E60F, 0x11EAAC, 0x11EAB0, 0x11EABC, 0x11ED0C, 0x11E3B9,
]


def fmt5_small(d):
    """Small 8x8 font strings, 00-terminated (tools/smallfont.py).

    Tables in sectors 46-47; inline labels in the 571-573 overlay follow an FF that ends
    a `02 ...` print command.
    """
    import re
    from smallfont import decode, table
    ok = set(table()) | {0xF0, 0xF1, 0xF2} | set(range(0x01, 0x10)) | set(range(0x96, 0xA0))
    letters = set(range(0x47, 0x97)) | set(range(0x21, 0x3B))
    out = []

    def add(a, raw):
        # Skip lookup tables that happen to decode (every other byte identical).
        if len(raw) > 8 and len(set(raw[1::2])) == 1:
            return
        if (len(raw) >= 2 and all(b in ok for b in raw)
                and sum(1 for b in raw if b in letters) >= 1):
            out.append({'fmt': 'small', 'abs': a, 'cap': len(raw), 'jp': decode(raw)})

    for lo, hi in ((46 * SECTOR + 0x0BD, 46 * SECTOR + 0x199),
                   (46 * SECTOR + 0x408, 47 * SECTOR + 0x489)):
        i = lo
        while i < hi:
            j = d.index(b'\x00', i)
            add(i, d[i:j])
            i = j + 1
    # Overlay labels sit between code bytes; their starts were picked out by hand.
    for a in OVERLAY_LABELS:
        j = d.index(b'\x00', a)
        add(a, d[a:j])
    return out


def fmt6_maps(d):
    """Map script messages: one entry per distinct table pointer of each script bank."""
    import mapscript as M
    out = []
    for s in M.find_banks(d):
        b = d[s * SECTOR:s * SECTOR + 2 * M.BANK]  # a message may run into the $C000 bank
        tb = M.table(b[:M.BANK])
        if not tb:
            continue
        t, ptrs = tb
        for p in sorted(set(q for q in ptrs if q is not None)):
            text, end = M.decode(b, p)
            if not M.is_text(text):
                continue
            out.append({'fmt': 'map', 'abs': s * SECTOR + p - M.ORG, 'cap': end - p,
                        'sector': s, 'addr': p, 'slots': [k for k, q in enumerate(ptrs) if q == p],
                        'jp': text})
    return out


# Name tables printed by RAM service $26: (sector of the 8 KB bank, table address, role).
# The same service prints the commentary dictionary (fmt2_dictionary).
SJIS_TABLES = [
    (46, 0x8199, 'player names'),
    (46, 0x8C89, 'item and skill names'),
    (566, 0x8BF2, 'enemy names'),
    (566, 0x8FA8, 'boss names'),
]


def fmt7_name_tables(d):
    """SJIS name tables: LE pointers, entry k runs from ptr[k] to ptr[k+1] (no terminator).

    The table ends where the first string starts. Empty entries are skipped.
    """
    out = []
    for sec, tab, role in SJIS_TABLES:
        base = sec * SECTOR
        ptrs, a = [], tab
        while not ptrs or a < min(ptrs):
            ptrs.append(d[base + a - 0x8000] | d[base + a - 0x8000 + 1] << 8)
            a += 2
        for k in range(len(ptrs) - 1):
            lo, hi = base + ptrs[k] - 0x8000, base + ptrs[k + 1] - 0x8000
            if hi > lo:
                out.append({'fmt': 'sjtab', 'abs': lo, 'cap': hi - lo, 'table': tab,
                            'sector': sec, 'index': k, 'role': role, 'jp': sjis_le(d[lo:hi])})
    return out


def main():
    import ovltext
    d = open(sys.argv[1], 'rb').read()
    # Append new formats at the end: ids are positional and tr/*.tsv refers to them.
    strings = (fmt1_menus(d) + fmt2_dictionary(d) + fmt3_lab(d) + fmt4_quiz(d) +
               fmt2_messages(d) + fmt5_small(d) + fmt6_maps(d) + fmt7_name_tables(d) +
               ovltext.extract(d))
    for n, s in enumerate(strings):
        s['id'] = n
        s['en'] = ''
        s['fr'] = ''
    json.dump(strings, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
    by = {}
    for s in strings:
        by[s['fmt']] = by.get(s['fmt'], 0) + 1
    print(len(strings), 'strings', by)


if __name__ == '__main__':
    main()
