"""Map script banks (format 6): the first 8 KB of each map file, mapped at $A000.

Header word 11 points at FFFF followed by the message-pointer table; messages follow the
table. Message grammar is the $94EE printer's: 00 end, FD wait, FE new page, else a
little-endian word: low byte 1x = control (high byte = argument), otherwise Shift-JIS.
"""
SECTOR = 2048
BANK = 0x2000
ORG = 0xA000
FIRST = [2050] + list(range(2114, 12111, 68))  # plus 35144..35180, see find_banks()


def find_banks(iso):
    n = len(iso) // SECTOR
    out = []
    for s in range(n):
        w = [iso[s * SECTOR + 2 * k] | iso[s * SECTOR + 2 * k + 1] << 8 for k in range(12)]
        if sum(1 for x in w if ORG <= x < ORG + BANK) >= 10 and w[0] != w[1]:
            out.append(s)
    return out


def word(b, a):
    return b[a - ORG] | b[a - ORG + 1] << 8


def decode(b, a):
    """Return (text, end_address) of the message at address a."""
    out, o = [], a - ORG
    while True:
        if o >= len(b) - 1:
            raise ValueError('message at %04X runs past the bank' % a)
        c = b[o]
        if c == 0:
            return ''.join(out), o + 1 + ORG
        if c == 0xFD:
            out.append('{FD}'); o += 1; continue
        if c == 0xFE:
            out.append('{FE}'); o += 1; continue
        lo, hi = b[o], b[o + 1]
        if lo & 0xF0 == 0x10:
            out.append('{%02X:%02X}' % (lo, hi))
        else:
            try:
                out.append(bytes([hi, lo]).decode('cp932'))
            except UnicodeDecodeError:
                out.append('{W%02X%02X}' % (hi, lo))
        o += 2


def table(b):
    """(table address, pointers) of a bank, or None when header word 11 is not a table.

    pointers[i] is message $BA = i + 1; None marks an FFFF hole inside the table.
    """
    t = word(b, ORG + 22)
    if not (ORG <= t < ORG + BANK - 2) or word(b, t) != 0xFFFF:
        return None
    ptrs, a = [], t + 2
    while a < ORG + BANK - 1:
        p = word(b, a)
        real = [q for q in ptrs if q is not None]
        if real and a >= min(real):
            break
        if p == 0xFFFF:
            ptrs.append(None)
        elif ORG <= p < ORG + BANK:
            ptrs.append(p)
        else:
            break
        a += 2
    while ptrs and ptrs[-1] is None:
        ptrs.pop()
    return t, ptrs


def is_text(text):
    """False for table entries that point at non-text data (tiles, padding)."""
    lines = text.replace('{FE}', '{FD}').split('{FD}')
    return '{W' not in text.replace('{W885C}', '') and all(len(l) < 200 for l in lines)
