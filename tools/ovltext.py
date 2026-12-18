"""Text replaced in place: field-menu overlay, manga exchange, save slots, bat list.

Formats (docs/NOTES.md, "In-place text"):
  le     LE Shift-JIS words + 0000, pair font; pointer per string, so zeros pad the end
         (records flagged exact are padded with spaces instead: a 0000 there would end
         a message early).
  msg    map-script message (format 6) inside its original span; an optional {SLOT}
         is a run of bytes the game fills in, kept at the same offset.
  hw     half-width string drawn in the small font through the table at bank 0x6A
         $93A0, padded with spaces to its original length.
  lefix  fixed 16-byte LE field without terminator (bat names copied into a slot).
  bmenu  battle menu entry (row, column, LE text + 0000; FFFF ends a block). Blocks
         stay in place, each entry padded with spaces to its length (the game writes
         into some at fixed addresses); a block that does not fit moves to free space
         and its table pointers follow (only the RELOCATABLE ones).
"""
import mapwrap
import smallfont

SECTOR = 2048
OVL = (1058, 0x6000)        # field-menu overlay: sector, address of its first byte
MANGA = (38, 0x4000)        # main program bank 0x69

# (overlay, address) of each pair-font menu word.
LE_WORDS = [(OVL, a) for a in (
    0x748B, 0x7495, 0x74A1, 0x74AD, 0x74B7, 0x74BD, 0x74C5, 0x74CB, 0x74D7, 0x74DF,
    0x74EB, 0x74F9, 0x74FF, 0x7505, 0x750B, 0x7513, 0x751D, 0x7525, 0x795F, 0x7967,
    0x796F, 0x7AA5)]

# Words drawn at column 10 of the fixed-size menu window (6 cells inside), so they
# may outgrow their Japanese length; longer ones move to the overlay tail.
WIDE_WORDS = (0x748B, 0x7495, 0x74B7, 0x74BD, 0x74C5, 0x74CB, 0x74D7, 0x74DF, 0x74EB,
              0x74F9, 0x74FF, 0x7505, 0x750B, 0x7513, 0x751D, 0x7525, 0x795F, 0x7967,
              0x796F)
WIDE_LIMIT = 12

# Messages: (overlay, address, slot) with slot = (offset from start, length) or None.
# Slot bytes are kept as on the disc (the inn price slot holds a ＺＺ placeholder).
MESSAGES = [(OVL, a, None) for a in (
    0x75D9, 0x7603, 0x761C, 0x7637, 0x7670, 0x7689, 0x769E, 0x76BD, 0x76EF, 0x7726,
    0x7752, 0x779F, 0x77D2, 0x77F6, 0x7828, 0x7856, 0x7874, 0x7894, 0x78B8,
    0x78CD, 0x78E6, 0x7918, 0x792D)] + [
    (OVL, 0x764E, (8, 12)), (OVL, 0x7785, (2, 4)), (OVL, 0x77BF, (2, 4)),
    (MANGA, 0x5839, None), (MANGA, 0x5863, None), (MANGA, 0x5878, None),
    (MANGA, 0x588F, (8, 16)), (MANGA, 0x58D0, None), (MANGA, 0x58EE, None),
    (MANGA, 0x592F, None)]

# Half-width strings: (overlay, address, fixed width or None for the original length).
HW = [(OVL, a, None) for a in (
    0x752F, 0x7551, 0x7556, 0x755D, 0x7566, 0x756F, 0x7577, 0x757D, 0x7582, 0x7590,
    0x7593, 0x7596, 0x7599, 0x759C, 0x759F, 0x75A2, 0x75A5, 0x75A8, 0x75AB, 0x75AE,
    0x75B1, 0x75B4, 0x75BC, 0x75C3, 0x75C7, 0x75CB, 0x75CF, 0x7977, 0x7999,
    0x7ABD)] + [(OVL, 0x79A0 + 11 * k, 10) for k in range(14)] + [
    ((66, 0x0000), a, None) for a in (0x641, 0x648, 0x64F)]

# Labels with a field drawn right after them: most visible characters.
HW_LIMIT = {0x7582: 8}      # "next level" label, the EX count follows at column 10

BAT_NAMES = [(MANGA, 0x59E5 + 16 * k) for k in range(6)]

BMENU = (550, 0x8000)       # battle program bank holding the menu blocks
BMENU_TABLE = (0x8CB6, 0x8D0C)
BMENU_AREA = (0x8D0C, 0x8F80)
BMENU_SKIP = (0x8E56,)      # blank lines the game fills in
RELOCATABLE = (0x8F14, 0x8F26, 0x8F4C, 0x8F74)
BMENU_FREE = [(0x9FD3, 0xA000)]

HW_TABLE = (42, 0x13A0)     # sector of bank 0x6A, offset of the 256-byte table


def abs_of(where, a):
    sec, org = where
    return sec * SECTOR + a - org


# --- half-width encoding -------------------------------------------------------------

def hw_decode(raw, table):
    """Readable text of a half-width string ('#'/'$' mark the voiced kana that follow;
    lowercase bytes are icons, shown as their small-font code)."""
    out = []
    for b in raw:
        out.append('{%02X}' % table[b] if 0x61 <= b <= 0x7A else bytes([b]).decode('cp932'))
    return ''.join(out)


def hw_inverse(iso):
    """Small-font code -> shortest byte sequence that the game's table maps to it."""
    t = iso[HW_TABLE[0] * SECTOR + HW_TABLE[1]:][:0x120]
    inv = {}
    for byte in range(0x20, 0x100):
        c = t[byte]
        if c and byte not in (0x23, 0x24, 0x7B, 0x7D) and c not in inv:
            inv[c] = bytes([byte])
    for k in range(0x20):                       # '#' + kana: $9480 indexed by kana-$B0
        c = t[0xE0 + k]
        if c and c not in inv:
            inv[c] = bytes([0x23, 0xB0 + k])
    for k in range(0x10):                       # '$' + kana: $94A0 indexed by kana-$C8
        c = t[0x100 + k]
        if c and c not in inv:
            inv[c] = bytes([0x24, 0xC8 + k])
    return inv


def hw_encode(text, inv):
    out = bytearray()
    for c in smallfont.encode(text):
        if c not in inv:
            raise KeyError('half-width: no byte for small code %02X in %r' % (c, text))
        out += inv[c]
    return bytes(out)


# --- extraction ----------------------------------------------------------------------

def _le_text(d, a):
    j = a
    while d[j] | d[j + 1]:
        j += 2
    return j, ''.join(bytes([d[k + 1], d[k]]).decode('cp932') for k in range(a, j, 2))


def _msg(d, a, slot):
    """(jp, span end) of the message at abs a; the slot shows as {SLOT}."""
    import mapscript as M
    head, tail = d[a:a + 0x200], None
    if slot:
        off, n = slot
        before = head[:off] + b'\0\0'
        t1, _ = M.decode(before, M.ORG)
        t2, e2 = M.decode(head[off + n:], M.ORG)
        return t1 + '{SLOT}' + t2, a + off + n + (e2 - M.ORG)
    t, e = M.decode(head, M.ORG)
    return t, a + (e - M.ORG)


def extract(d):
    out = []
    for where, a in LE_WORDS:
        x = abs_of(where, a)
        j, txt = _le_text(d, x)
        r = {'fmt': 'le', 'abs': x, 'cap': j - x, 'jp': txt}
        if a in WIDE_WORDS:
            r['limit'] = max(WIDE_LIMIT, j - x)
        out.append(r)
    starts = sorted(abs_of(w, a) for w, a, _ in MESSAGES)
    for where, a, slot in MESSAGES:
        x = abs_of(where, a)
        jp, end = _msg(d, x, slot)
        nxt = [s for s in starts if s > x]
        span = (nxt[0] if nxt and nxt[0] - x < 0x200 else end) - x
        r = {'fmt': 'msg', 'abs': x, 'cap': span, 'jp': jp}
        if slot:
            r['slot'] = list(slot)
            fill = d[x + slot[0]:x + slot[0] + slot[1]]
            if any(fill):
                r['fill'] = fill.hex()
        out.append(r)
    table = d[HW_TABLE[0] * SECTOR + HW_TABLE[1]:][:0x100]
    for where, a, width in HW:
        x = abs_of(where, a)
        j = d.index(b'\0', x)
        r = {'fmt': 'hw', 'abs': x, 'cap': width or j - x, 'jp': hw_decode(d[x:j], table)}
        if a in HW_LIMIT:
            r['limit'] = HW_LIMIT[a]
        out.append(r)
    for where, a in BAT_NAMES:
        x = abs_of(where, a)
        txt = ''.join(bytes([d[k + 1], d[k]]).decode('cp932') for k in range(x, x + 16, 2))
        out.append({'fmt': 'lefix', 'abs': x, 'cap': 16, 'jp': txt})
    return out + extract_bmenu(d)


def bmenu_blocks(d):
    """[(block address, [(row, col, text address, text bytes)])] in disc order."""
    out, a = [], BMENU_AREA[0]
    while a < BMENU_AREA[1]:
        start, ents = a, []
        while True:
            x = abs_of(BMENU, a)
            if d[x] == 0xFF and d[x + 1] == 0xFF:
                a += 2
                break
            j = x + 2
            while d[j] | d[j + 1]:
                j += 2
            ents.append((d[x], d[x + 1], a + 2, j - x - 2))
            a += j - x + 2
        out.append((start, ents))
    return out


def extract_bmenu(d):
    out = []
    for block, ents in bmenu_blocks(d):
        if block in BMENU_SKIP:
            continue
        for k, (row, col, a, n) in enumerate(ents):
            x = abs_of(BMENU, a)
            jp = ''.join(bytes([d[i + 1], d[i]]).decode('cp932') for i in range(x, x + n, 2))
            out.append({'fmt': 'bmenu', 'abs': x, 'cap': n, 'block': block, 'entry': k,
                        'row': row, 'col': col, 'jp': jp.rstrip('\u3000')})
    return out


def bmenu_limit(s):
    """Most Latin characters. The panels are not seen yet, so an entry keeps its Japanese
    width, except first-column skill entries, which may fill the 4 cells before column 18."""
    if s['block'] in (0x8F26, 0x8F4C) and s['col'] == 10:
        return 8
    return s['cap']


def build_bmenu(d, strings, lang, font):
    """{abs: bytes} writes for the battle menus (d: the original disc image)."""
    rows = {(s['block'], s['entry']): s for s in strings if s['fmt'] == 'bmenu'}
    writes, moved, free = {}, [], list(BMENU_FREE)
    for block, ents in bmenu_blocks(d):
        texts = []
        for k, (row, col, a, n) in enumerate(ents):
            s = rows.get((block, k))
            texts.append(s[lang] if s and s.get(lang) else None)
        fits = all(t is None or len(t) <= n for t, (_, _, _, n) in zip(texts, ents))
        if fits:
            for t, (row, col, a, n) in zip(texts, ents):
                if t is not None:
                    writes[abs_of(BMENU, a)] = font.encode_line(t.ljust(n))[:n]
            continue
        if block not in RELOCATABLE:
            raise ValueError('battle menu %04X does not fit in place' % block)
        data = bytearray()
        for t, (row, col, a, n) in zip(texts, ents):
            x = abs_of(BMENU, a)
            body = font.encode_line(t) if t is not None else bytes(d[x:x + n])
            data += bytes([row, col]) + body + b'\0\0'
        data += b'\xff\xff'
        moved.append((block, bytes(data)))
    # Moved blocks first free their old space, then take the first gap that fits.
    for block, data in moved:
        ents = dict(bmenu_blocks(d))[block]
        end = ents[-1][2] + ents[-1][3] + 4
        free.append((block, end))
    free.sort()
    merged = []
    for lo, hi in free:
        if merged and merged[-1][1] == lo:
            merged[-1] = (merged[-1][0], hi)
        else:
            merged.append((lo, hi))
    free = merged
    for block, data in sorted(moved, key=lambda m: -len(m[1])):
        for i, (lo, hi) in enumerate(free):
            if hi - lo >= len(data):
                writes[abs_of(BMENU, lo)] = data
                free[i] = (lo + len(data), hi)
                for p in range(BMENU_TABLE[0], BMENU_TABLE[1], 2):
                    x = abs_of(BMENU, p)
                    if d[x] | d[x + 1] << 8 == block:
                        writes[x] = bytes([lo & 0xFF, lo >> 8])
                break
        else:
            raise ValueError('battle menu %04X: no free space for %d bytes' % (block, len(data)))
    return writes


# --- insertion -----------------------------------------------------------------------

def _pair_line(text, font):
    return font.encode_line(text) if text else b''


def encode(s, lang, font, inv):
    """Bytes for record s, exactly s['cap'] long (msg: the whole span)."""
    text = s[lang]
    cap = s['cap']
    if s['fmt'] == 'le':
        body = _pair_line(text, font)
        if s.get('exact'):
            body = _pair_line(text.ljust(cap), font)[:cap]
            if len(body) != cap:
                raise ValueError('%d: %r must fill %d bytes' % (s['id'], text, cap))
            return body
        if len(body) > cap:
            raise ValueError('%d: %r needs %d bytes, has %d' % (s['id'], text, len(body), cap))
        return body + b'\0' * (cap + 2 - len(body))
    if s['fmt'] == 'lefix':
        body = _pair_line(text.ljust(cap), font)[:cap]
        if len(body) != cap or len(text) > cap:
            raise ValueError('%d: %r must fit %d chars' % (s['id'], text, cap))
        return body
    if s['fmt'] == 'hw':
        body = hw_encode(text.ljust(cap), inv)
        if len(body) > cap:
            raise ValueError('%d: %r needs %d bytes, has %d' % (s['id'], text, len(body), cap))
        return body + b'\0'
    if s['fmt'] == 'msg':
        return _encode_msg(s, text, font)
    raise ValueError(s['fmt'])


def _encode_msg(s, text, font):
    import mapinsert
    cap = s['cap']
    if 'slot' not in s:
        body = mapinsert.encode(text, font)
    else:
        off, n = s['slot']
        pre, post = text.split('{SLOT}')
        head = _raw_msg(pre, font)
        if len(head) > off:
            raise ValueError('%d: text before {SLOT} needs %d bytes, has %d'
                             % (s['id'], len(head), off))
        pad = (off - len(head)) // 2
        head = _raw_msg(pre + ' ' * (2 * pad), font)
        if len(head) != off:
            raise ValueError('%d: cannot pad text before {SLOT} to %d bytes' % (s['id'], off))
        fill = bytes.fromhex(s['fill']) if 'fill' in s else b'\0' * n
        body = head + fill + _raw_msg(post, font) + b'\0'
    if len(body) > cap:
        raise ValueError('%d: message needs %d bytes, has %d' % (s['id'], len(body), cap))
    return body + b'\0' * (cap - len(body))


def _raw_msg(text, font):
    """Map-format bytes without wrapping or terminator (slot messages are laid out by hand)."""
    out = bytearray()
    for t in mapwrap.tokens(text):
        if t in ('{FD}', '{FE}'):
            out.append(0xFD if t == '{FD}' else 0xFE)
        elif mapwrap.CTRL.fullmatch(t):
            out += bytes([int(t[1:3], 16), int(t[4:6], 16)])
        else:
            out += font.encode_line(t)
    return bytes(out)


def width_problems(s, text):
    """Checks for check_tsv: slot kept, before-slot room, field widths."""
    out = []
    if s['fmt'] == 'msg' and 'slot' in s and text.count('{SLOT}') != 1:
        out.append('{SLOT} must appear once')
    if s['fmt'] == 'hw' and len(smallfont.encode(text)) > s.get('limit', s['cap']):
        out.append('%d chars, limit %d' % (len(smallfont.encode(text)), s.get('limit', s['cap'])))
    if s['fmt'] in ('lefix',) and len(text) > s['cap']:
        out.append('%d chars, limit %d' % (len(text), s['cap']))
    if s['fmt'] == 'le' and len(text) > s.get('limit', s['cap']):
        out.append('%d chars, limit %d' % (len(text), s.get('limit', s['cap'])))
    if s['fmt'] == 'bmenu' and len(text) > bmenu_limit(s):
        out.append('%d chars, limit %d' % (len(text), bmenu_limit(s)))
    return out


def encode_problems(s, text, font, inv):
    """Byte-budget check of one translation (le words within their limit may move)."""
    if s['fmt'] == 'bmenu' or (s['fmt'] == 'le' and len(text) > s['cap']):
        return []
    try:
        encode(dict(s, en=text), 'en', font, inv)
    except (ValueError, KeyError) as e:
        return [str(e)]
    return []


# --- whole build ---------------------------------------------------------------------

RELOC_FREE = [(OVL, 0x7EAC, 0x8000)]        # FF tail of the resident overlay (bank 0x74)
CODE_SECTORS = [(34, 82), (546, 574), (1058, 1070)]
OVL_FILE = (1058, 1070)                     # code that references the overlay's strings


def _refs(d, addr):
    """(immediate sites, raw word sites) of addr: LDA #lo ... LDA #hi pairs in the
    overlay file, and plain 16-bit words anywhere in live code."""
    import re
    lo, hi = addr & 0xFF, addr >> 8
    imm, raw = [], []
    a, b = OVL_FILE[0] * SECTOR, OVL_FILE[1] * SECTOR
    pat = re.compile(re.escape(bytes([0xA9, lo])) + b'[\x85\x8D].{1,2}' +
                     re.escape(bytes([0xA9, hi])), re.S)
    for m in pat.finditer(d, a, b):
        imm.append((m.start() + 1, m.end() - 1))
    for s0, s1 in CODE_SECTORS:
        for m in re.finditer(re.escape(bytes([lo, hi])), d[s0 * SECTOR:s1 * SECTOR]):
            raw.append(s0 * SECTOR + m.start())
    return imm, raw


def build_inplace(d, strings, lang, font):
    """{abs: bytes} for every in-place format; text that does not fit moves to the
    overlay tail when all its references are known immediates."""
    inv = hw_inverse(d)
    writes, moved = {}, []
    msg_spans = [(s['abs'], s['abs'] + s['cap']) for s in strings if s['fmt'] == 'msg']
    for s in strings:
        if s['fmt'] not in ('le', 'msg', 'hw', 'lefix') or not s.get(lang):
            continue
        if s['fmt'] == 'le' and any(lo <= s['abs'] < hi for lo, hi in msg_spans):
            continue            # written as part of its message
        try:
            writes[s['abs']] = encode(s, lang, font, inv)
        except ValueError:
            if s['fmt'] not in ('le', 'msg') or 'slot' in s or s.get('exact'):
                raise
            moved.append(s)
    free = [(abs_of(w, lo), abs_of(w, hi)) for w, lo, hi in RELOC_FREE]
    for s in moved:
        sec, org = OVL
        addr = s['abs'] - sec * SECTOR + org
        if not OVL_FILE[0] * SECTOR <= s['abs'] < (OVL_FILE[0] + 4) * SECTOR:
            raise ValueError('%d: only overlay text can move' % s['id'])
        imm, raw = _refs(d, addr)
        raw = [r for r in raw if not any(i - 1 <= r <= j for i, j in imm)]
        if not imm or raw:
            raise ValueError('%d: does not fit and its references are not all known '
                             '(immediates %d, other words %d)' % (s['id'], len(imm), len(raw)))
        big = dict(s, cap=0x200)
        data = encode(big, lang, font, inv)
        data = data.rstrip(b'\0') + (b'\0\0' if s['fmt'] == 'le' else b'\0')
        if s['fmt'] == 'le' and len(data) % 2:
            data += b'\0'
        for k, (lo, hi) in enumerate(free):
            if hi - lo >= len(data):
                writes[lo] = data
                free[k] = (lo + len(data), hi)
                new = lo - sec * SECTOR + org
                for i, j in imm:
                    writes[i] = bytes([new & 0xFF])
                    writes[j] = bytes([new >> 8])
                break
        else:
            raise ValueError('%d: overlay tail is full' % s['id'])
    writes.update(build_bmenu(d, strings, lang, font))
    return writes
