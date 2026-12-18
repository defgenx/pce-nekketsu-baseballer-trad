#!/usr/bin/env python3
"""Build work/strings.json: every known text string, with its format and disc location.

Usage: extract_all.py track2.iso OUT.json
Formats are described in docs/NOTES.md ("Text formats").
"""
import json
import sys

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
        out.append({'fmt': 'le', 'abs': a, 'cap': end - a - 2, 'jp': text})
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


def main():
    d = open(sys.argv[1], 'rb').read()
    strings = fmt1_menus(d) + fmt2_dictionary(d) + fmt3_lab(d) + fmt4_quiz(d)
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
