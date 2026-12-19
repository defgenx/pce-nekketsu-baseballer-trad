"""Pair font: two Latin characters per 12x12 System Card cell.

Text is cut into 2-character chunks per line; each distinct chunk gets a pair code
(LE word lo = 0x40..0xFC, hi = 0xE0..0xEF then 0xF1..0xF9). The glyph hook (pairhook.py)
turns a code into a cell from two 6x12 glyphs. See docs/NOTES.md "Pair font".
"""
import latinfont

# Glyph ids are positions in this string; at most 128 (one byte per row plane).
CHARSET = (" ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
           ".,!?'\"-:;()/&+%*~…’àâäçéèêëîïôöùûüœÀÂÇÉÈÊÎÔŒ«»#=<>☆")
assert len(CHARSET) <= 128 and len(set(CHARSET)) == len(CHARSET)

HI = list(range(0xE0, 0xF0)) + list(range(0xF1, 0xFA))
LO = list(range(0x40, 0xFD))
MAX_CODES = len(HI) * len(LO)
# Codes never handed out: the map printer ($95B8) means to draw E3C4 as custom glyph F000
# but tests only the high byte of code - E3C4, so it does so for all of E3C4-E4C3.
RESERVED = {(lo, hi) for hi in (0xE3, 0xE4) for lo in LO if 0xE3C4 <= hi << 8 | lo <= 0xE4C3}
ROWS = 14       # cell rows 2-15 of the 16-row buffer; the BIOS 12x12 path fills 2-13
PLANE = 128


def lowered(rows):
    """12-row glyph moved three rows down, toward the menu cursor (cell rows 8-12); a
    3-row descender loses one of its two equal middle rows to fit the 14 cell rows."""
    rows = list(rows)
    if rows[11]:
        assert rows[9] == rows[10], 'descender rows 9 and 10 differ'
        rows = rows[:10] + rows[11:] + [0]
    return [0, 0, 0] + rows[:ROWS - 3]


def code_of(n):
    """Pair index -> (lo, hi) bytes."""
    return LO[n % len(LO)], HI[n // len(LO)]


def chunks(line):
    if len(line) % 2:
        line += ' '
    return [line[k:k + 2] for k in range(0, len(line), 2)]


class PairFont:
    def __init__(self):
        self.codes = {}
        self.next = 0

    def code(self, pair):
        for ch in pair:
            if ch not in CHARSET:
                raise KeyError('character %r not in CHARSET' % ch)
        if pair not in self.codes:
            while self.next < MAX_CODES and code_of(self.next) in RESERVED:
                self.next += 1
            if self.next >= MAX_CODES:
                raise OverflowError('out of pair codes')
            self.codes[pair] = self.next
            self.next += 1
        return code_of(self.codes[pair])

    def encode_line(self, line):
        """LE bytes for one line of Latin text."""
        out = bytearray()
        for p in chunks(line):
            lo, hi = self.code(p)
            out += bytes([lo, hi])
        return bytes(out)

    def planes(self):
        """ROWS planes of 128 bytes: plane r, byte g = row r of glyph g, 6 px in bits 7..2."""
        out = bytearray(ROWS * PLANE)
        for g, ch in enumerate(CHARSET):
            rows = lowered(latinfont.glyph(ch, 12))
            for r in range(ROWS):
                out[r * PLANE + g] = (rows[r] << 2) & 0xFF
        return bytes(out)

    def table(self):
        """Pair table: per code, the two glyph ids, ordered by code index (a reserved
        index keeps a blank entry)."""
        out = bytearray(2 * self.next)
        for pair, n in self.codes.items():
            out[2 * n] = CHARSET.index(pair[0])
            out[2 * n + 1] = CHARSET.index(pair[1])
        return bytes(out)
