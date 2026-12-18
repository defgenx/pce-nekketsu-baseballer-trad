"""Encode translated map messages and rebuild a script bank's message area.

A bank's messages are rewritten from its first table message to $BFFF, or to the end of
the last original message when one runs past it (the tail is leftover data, see
docs/NOTES.md format 6); table pointers are updated in place. Pass the bank with the
8 KB that follows it.
"""
import mapscript as M
import mapwrap

END = 0xC000


def encode(text, font):
    """Bytes of one wrapped message (with the 00 terminator)."""
    out = bytearray()
    for t in mapwrap.wrap(text):
        if t in ('{FD}', '{FE}'):
            out.append(0xFD if t == '{FD}' else 0xFE)
        elif mapwrap.CTRL.fullmatch(t):
            out += bytes([int(t[1:3], 16), int(t[4:6], 16)])
        elif t.startswith('{W'):
            w = int(t[2:6], 16)
            out += bytes([w & 0xFF, w >> 8])
        else:
            out += font.encode_line(t)
    out.append(0)
    return bytes(out)


def size(text):
    """Encoded size without allocating pair codes."""
    n = 1
    for t in mapwrap.wrap(text):
        if t in ('{FD}', '{FE}'):
            n += 1
        elif t.startswith('{'):
            n += 2
        else:
            n += 2 * ((len(t) + 1) // 2)
    return n


def room(bank_bytes):
    """(first message address, bytes available) for a script bank and the bank after it."""
    t, ptrs = M.table(bank_bytes[:M.BANK])
    live = [p for p in ptrs if p is not None]
    end = max([END] + [M.decode(bank_bytes, p)[1] for p in live])
    return min(live), end - min(live)


def build(bank_bytes, texts, font):
    """Rebuilt copy of bank_bytes: texts maps old message address -> translated text."""
    b = bytearray(bank_bytes)
    t, ptrs = M.table(b[:M.BANK])
    first, avail = room(b)
    blob, new_addr = bytearray(), {}
    for old in sorted(set(p for p in ptrs if p is not None)):
        if old not in texts:
            continue
        new_addr[old] = first + len(blob)
        blob += encode(texts[old], font)
    if len(blob) > avail:
        raise OverflowError('bank needs %d bytes, has %d' % (len(blob), avail))
    b[first - M.ORG:first - M.ORG + len(blob)] = blob
    for k, p in enumerate(ptrs):
        if p in new_addr:
            a = t + 2 + 2 * k - M.ORG
            b[a:a + 2] = bytes([new_addr[p] & 0xFF, new_addr[p] >> 8])
    return bytes(b)
