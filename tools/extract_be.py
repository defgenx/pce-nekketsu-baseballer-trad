#!/usr/bin/env python3
"""Extract big-endian Shift-JIS script messages (FD FF-terminated) from track2.iso.

Usage: extract_be.py track2.iso OUT.json

A message is a run of Shift-JIS characters and control bytes ending in FD FF.
Control bytes are kept as {XX}. See docs/NOTES.md, "Text formats", format 3.
"""
import json
import sys

CTRL_ONE = {0xFC, 0xFD}          # newline, page break
CTRL_ARG = {0xF5, 0xF6, 0xF7}    # followed by one argument byte (F7 has none, see below)


def is_lead(x):
    return 0x81 <= x <= 0x9F or 0xE0 <= x <= 0xEA


def is_trail(y):
    return 0x40 <= y <= 0xFC and y != 0x7F


def parse_message(d, i, limit):
    """Parse from i; return (end_index_after_FDFF, text, n_chars) or None."""
    out = []
    chars = 0
    j = i
    while j < limit - 1:
        x = d[j]
        if x == 0xFD and d[j + 1] == 0xFF:
            return j + 2, ''.join(out), chars
        if is_lead(x) and is_trail(d[j + 1]):
            try:
                out.append(d[j:j + 2].decode('cp932'))
            except UnicodeDecodeError:
                return None
            chars += 1
            j += 2
            continue
        if x in CTRL_ONE:
            out.append('{%02X}' % x)
            j += 1
            continue
        if x == 0xF7:
            out.append('{F7}')
            j += 1
            continue
        if x in (0xF5, 0xF6):
            out.append('{%02X}{%02X}' % (x, d[j + 1]))
            j += 2
            continue
        return None
    return None


def main():
    d = open(sys.argv[1], 'rb').read()
    msgs = []
    i = 0
    n = len(d)
    while i < n - 1:
        r = parse_message(d, i, min(n, i + 4096))
        if r and r[2] >= 4:
            end, text, chars = r
            msgs.append({'sector': i // 2048, 'offset': i % 2048, 'abs': i,
                         'length': end - i, 'jp': text})
            i = end
        else:
            i += 1
    json.dump(msgs, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
    total = sum(len(m['jp']) for m in msgs)
    print(len(msgs), 'messages,', total, 'text chars (incl. codes)')


if __name__ == '__main__':
    main()
