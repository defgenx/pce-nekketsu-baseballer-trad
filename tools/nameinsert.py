"""Rebuild the name bank (bank 0x6B, disc sector 46): small-font and SJIS name tables.

The pointer tables stay at their addresses (code loads them as immediates); every
string is packed again into the old string spans plus the free tail `$9A89`-`$9FFF`.
SJIS tables (format sjtab) take each entry's length from the next pointer, so their
strings are written as one contiguous block. See docs/NOTES.md ("Name bank").
"""
import smallfont

SECTOR = 2048
BANK_SECTOR = 46
ORG = 0x8000
FREE_TAIL = (0x9A89, 0xA000)
SMALL_TABLES = [(0x809A, 0x80BA), (0x812B, 0x8147), (0x821F, 0x8407)]  # [start, end)


def addr(abs_off):
    return abs_off - BANK_SECTOR * SECTOR + ORG


def in_bank(s):
    return 0 <= s['abs'] - BANK_SECTOR * SECTOR < 0x2000


class Pool:
    """First-fit allocator over free [start, end) address ranges."""

    def __init__(self, ranges):
        self.free = sorted(list(r) for r in ranges)

    def take(self, n):
        for r in sorted(self.free, key=lambda r: r[1] - r[0]):
            if r[1] - r[0] >= n:
                a = r[0]
                r[0] += n
                return a
        raise OverflowError('name bank: no room for %d bytes' % n)


def build(bank, strings, lang, font):
    """New bank bytes. strings: strings.json records; lang 'en' or 'fr'; font: PairFont."""
    b = bytearray(bank)
    small = [s for s in strings if s['fmt'] == 'small' and in_bank(s)]
    sjtab = [s for s in strings if s['fmt'] == 'sjtab' and s['sector'] == BANK_SECTOR]
    spans = [(addr(s['abs']), addr(s['abs']) + s['cap'] + 1) for s in small]
    tables = {}
    for s in sjtab:
        tables.setdefault(s['table'], []).append(s)
    for t, rows in tables.items():
        lo = min(addr(s['abs']) for s in rows)
        hi = max(addr(s['abs']) + s['cap'] for s in rows)
        spans.append((lo, hi))
    for lo, hi in spans:
        b[lo - ORG:hi - ORG] = b'\xff' * (hi - lo)
    pool = Pool(_merge(spans + [FREE_TAIL]))

    # SJIS tables: one block each, pointers rewritten for every entry.
    for t, rows in sorted(tables.items()):
        by_index = {s['index']: s for s in rows}
        n = _table_len(bank, t)
        blobs = []
        for k in range(n - 1):
            s = by_index.get(k)
            if s is None:
                blobs.append(b'')
            elif s[lang]:
                blobs.append(font.encode_line(s[lang]))
            else:
                a = addr(s['abs'])
                blobs.append(bytes(bank[a - ORG:a - ORG + s['cap']]))
        block = b''.join(blobs)
        at = pool.take(len(block))
        b[at - ORG:at - ORG + len(block)] = block
        p = at
        for k in range(n):
            _put(b, t + 2 * k, p)
            if k < n - 1:
                p += len(blobs[k])

    # Small-font strings: each 00-terminated; pointers in the three tables follow.
    moved = {}
    for s in small:
        old = addr(s['abs'])
        raw = smallfont.encode(s[lang]) if s[lang] else bytes(bank[old - ORG:old - ORG + s['cap']])
        at = pool.take(len(raw) + 1)
        b[at - ORG:at - ORG + len(raw) + 1] = raw + b'\x00'
        moved[old] = at
    for lo, hi in SMALL_TABLES:
        for a in range(lo, hi, 2):
            p = bank[a - ORG] | bank[a - ORG + 1] << 8
            if p in moved:
                _put(b, a, moved[p])
    return bytes(b)


def _put(b, a, v):
    b[a - ORG] = v & 0xFF
    b[a - ORG + 1] = v >> 8


def _table_len(bank, t):
    ptrs, a = [], t
    while not ptrs or a < min(ptrs):
        ptrs.append(bank[a - ORG] | bank[a - ORG + 1] << 8)
        a += 2
    return len(ptrs)


def _merge(ranges):
    out = []
    for lo, hi in sorted(ranges):
        if out and lo <= out[-1][1]:
            out[-1][1] = max(out[-1][1], hi)
        else:
            out.append([lo, hi])
    return out


SJTAB_LIMIT = {'player names': 12, 'item and skill names': 22, 'enemy names': 16,
               'boss names': 16}


def group(s):
    """Display group of a small-font or name-table string."""
    if s['fmt'] == 'sjtab':
        return s['role']
    i = s['id']
    if 289 <= i <= 301:
        return 'player names'
    if 302 <= i <= 405:
        return 'items'
    if 406 <= i <= 543:
        return 'skills'
    return 'labels'


def cells(text):
    """Screen cells of a small-font string: each {XX} code is one cell."""
    import re
    return len(re.findall(r'\{[0-9A-F]{2}\}|.', text, re.S))


def limit(s):
    """Most screen cells a translation may use (labels: the Japanese width)."""
    if s['fmt'] == 'sjtab':
        return SJTAB_LIMIT[s['role']]
    return {'player names': 8, 'items': 13, 'skills': 13}.get(group(s)) or cells(s['jp'])
