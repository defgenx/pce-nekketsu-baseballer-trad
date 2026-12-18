#!/usr/bin/env python3
"""Write or check a BPS patch (the format Flips and beat apply).

Usage: mkbps.py SOURCE TARGET OUT.bps      write the patch
       mkbps.py --apply SOURCE PATCH OUT    apply it (used to verify a written patch)

Source and target must have the same size (a disc image with sectors changed in place).
"""
import sys
import zlib

BLOCK = 2352


def _num(n):
    out = bytearray()
    while True:
        x = n & 0x7F
        n >>= 7
        if n == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        n -= 1


def _read_num(p, i):
    n, shift = 0, 1
    while True:
        x = p[i]
        i += 1
        n += (x & 0x7F) * shift
        if x & 0x80:
            return n, i
        shift <<= 7
        n += shift


def _crc(f):
    c = 0
    f.seek(0)
    while True:
        b = f.read(1 << 20)
        if not b:
            return c
        c = zlib.crc32(b, c)


def runs(src, dst):
    """(start, end) of every differing byte run, comparing block by block."""
    out, pos = [], 0
    while True:
        a, b = src.read(BLOCK), dst.read(BLOCK)
        if not b:
            return out
        if a != b:
            k = 0
            while k < len(b):
                if k < len(a) and a[k] == b[k]:
                    k += 1
                    continue
                j = k
                while j < len(b) and (j >= len(a) or a[j] != b[j]):
                    j += 1
                if out and out[-1][1] == pos + k:
                    out[-1] = (out[-1][0], pos + j)
                else:
                    out.append((pos + k, pos + j))
                k = j
        pos += len(b)


def write(src_path, dst_path, out_path):
    with open(src_path, 'rb') as src, open(dst_path, 'rb') as dst:
        size = dst.seek(0, 2)
        if src.seek(0, 2) != size:
            raise SystemExit('source and target sizes differ')
        src.seek(0)
        dst.seek(0)
        diff = runs(src, dst)
        p = bytearray(b'BPS1' + _num(size) + _num(size) + _num(0))
        at = 0
        for lo, hi in diff:
            if lo > at:
                p += _num(((lo - at - 1) << 2) | 0)         # SourceRead
            dst.seek(lo)
            p += _num(((hi - lo - 1) << 2) | 1) + dst.read(hi - lo)   # TargetRead
            at = hi
        if size > at:
            p += _num(((size - at - 1) << 2) | 0)
        p += _crc(src).to_bytes(4, 'little') + _crc(dst).to_bytes(4, 'little')
        p += zlib.crc32(p).to_bytes(4, 'little')
    open(out_path, 'wb').write(p)
    print('%s: %d bytes, %d runs' % (out_path, len(p), len(diff)))


def apply(src_path, patch_path, out_path):
    p = open(patch_path, 'rb').read()
    if p[:4] != b'BPS1' or zlib.crc32(p[:-4]) != int.from_bytes(p[-4:], 'little'):
        raise SystemExit('not a valid BPS patch')
    i = 4
    ssize, i = _read_num(p, i)
    tsize, i = _read_num(p, i)
    meta, i = _read_num(p, i)
    i += meta
    with open(src_path, 'rb') as src, open(out_path, 'wb') as out:
        if _crc(src) != int.from_bytes(p[-12:-8], 'little'):
            raise SystemExit('source does not match the patch')
        at = 0
        while i < len(p) - 12:
            x, i = _read_num(p, i)
            n, kind = (x >> 2) + 1, x & 3
            if kind == 0:
                src.seek(at)
                out.write(src.read(n))
            elif kind == 1:
                out.write(p[i:i + n])
                i += n
            else:
                raise SystemExit('copy actions are not used by mkbps')
            at += n
    with open(out_path, 'rb') as f:
        if _crc(f) != int.from_bytes(p[-8:-4], 'little'):
            raise SystemExit('target checksum mismatch')
    print('%s: ok' % out_path)


if __name__ == '__main__':
    if sys.argv[1] == '--apply':
        apply(*sys.argv[2:5])
    else:
        write(*sys.argv[1:4])
