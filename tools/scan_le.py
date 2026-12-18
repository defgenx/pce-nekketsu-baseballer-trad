#!/usr/bin/env python3
"""Find 16-bit little-endian Shift-JIS strings (0000-terminated) in a disc range.
Usage: scan_le.py track2.iso FIRST_SECTOR LAST_SECTOR [MINCHARS]"""
import sys


def is_sjis(hi, lo):
    if not (0x81 <= hi <= 0x9F or 0xE0 <= hi <= 0xEA):
        return False
    return 0x40 <= lo <= 0xFC and lo != 0x7F


def scan(data, start, minchars):
    out = []
    i = 0
    n = len(data)
    while i < n - 1:
        j = i
        chars = 0
        while j < n - 1:
            lo, hi = data[j], data[j + 1]
            if is_sjis(hi, lo):
                chars += 1
                j += 2
            elif hi in (0xFD, 0xFE) or (hi & 0xF0) == 0x10 or (lo == 0x01 and hi < 0x10) or (lo == 0xFF and hi == 0xFF):
                j += 2  # control word
            else:
                break
        terminated = j < n - 1 and data[j] == 0 and data[j + 1] == 0
        if chars >= minchars and terminated:
            words = data[i:j]
            text = ''.join(
                bytes([words[k + 1], words[k]]).decode('cp932', errors='replace')
                if is_sjis(words[k + 1], words[k])
                else '{%02X%02X}' % (words[k + 1], words[k])
                for k in range(0, len(words), 2))
            out.append((start + i, j + 2 - i, text))
            i = j + 2
        else:
            i += 1 if j == i else 2 if chars == 0 else (j - i)
    return out


def main():
    path, first, last = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    minchars = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    d = open(path, 'rb').read()
    blob = d[first * 2048:(last + 1) * 2048]
    for off, ln, text in scan(blob, first * 2048, minchars):
        print('%d+%03X\t%d\t%s' % (off // 2048, off % 2048, ln, text))


if __name__ == '__main__':
    main()
