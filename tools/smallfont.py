"""Small 8x8 font encoding (format 5): one byte per character, 00-terminated.

Tiles live on disc at sector 74, 32 bytes per code. F0/F1 switch hiragana/katakana;
both scripts share the codes below.
"""

KANA = ('ぁぃぅぇぉゃゅょっー'  # 0x47-0x50
        'あいうえおかきくけこさしすせそたちつてと'  # 0x51-0x64
        'なにぬねのはひふへほまみむめもやゆよらりるれろわん'  # 0x65-0x7D
        'がぎぐげござじずぜぞだづでどばびぶべぼぱぴぷぺぽゔ')  # 0x7E-0x96
FONT_SECTOR = 74


def table():
    t = {0x40: '　', 0x41: '。', 0x42: '「', 0x43: '」', 0x44: '、', 0x45: '・', 0x46: '×'}
    for i in range(10):
        t[0x10 + i] = '０１２３４５６７８９'[i]
    for i in range(26):
        t[0x21 + i] = chr(ord('Ａ') + i)
    for i, ch in enumerate(KANA):
        t[0x47 + i] = ch
    return t


def decode(bs):
    """Bytes (without terminator) to text; katakana while F1 is in effect."""
    t = table()
    out, kata = [], False
    for b in bs:
        if b == 0xF1:
            kata = True
        elif b == 0xF0:
            kata = False
        elif b in t:
            ch = t[b]
            if kata and 'ぁ' <= ch <= 'ゖ':
                ch = chr(ord(ch) + 0x60)
            out.append(ch)
        else:
            out.append('{%02X}' % b)
    return ''.join(out)


# --- Latin (translation) ---------------------------------------------------------------
# Game glyphs kept: capitals 21-3A, digits 10-19, the symbols below, space 40.
# New glyphs replace codes 41-96 (kana and 。「」、・×): lowercase at 41-5A (ASCII - 20,
# like the capitals), then EXTRA in order from 5B.
KEPT = {' ': 0x40, '!': 0x01, '%': 0x05, '(': 0x08, ')': 0x09, '+': 0x0B, '-': 0x0D,
        ':': 0x1A, '=': 0x1D, '?': 0x1F, '~': 0x3E}
EXTRA = ".,'\";/&*#<>…’àâäçéèêëîïôöùûüœÀÂÇÉÈÊÎÔŒ«»☆"
FIRST_EXTRA = 0x5B
LAST_FREE = 0x96
# Row colours of the game glyphs (background 3; rows 4 and 5 shaded).
SHADE = [15, 15, 15, 15, 13, 14, 15, 15]
BG = 3


def latin_codes():
    t = dict(KEPT)
    for i in range(10):
        t[str(i)] = 0x10 + i
    for i in range(26):
        t[chr(65 + i)] = 0x21 + i
        t[chr(97 + i)] = 0x41 + i
    for i, ch in enumerate(EXTRA):
        t[ch] = FIRST_EXTRA + i
    assert max(t.values()) <= LAST_FREE
    return t


def encode(text):
    """Translated small-font string to bytes (no terminator); {XX} passes a raw byte."""
    import re
    t = latin_codes()
    out = bytearray()
    for tok in re.findall(r'\{[0-9A-F]{2}\}|.', text, re.S):
        if len(tok) == 4:
            out.append(int(tok[1:3], 16))
        elif tok in t:
            out.append(t[tok])
        else:
            raise KeyError('no small-font glyph for %r' % tok)
    return bytes(out)


# Accent marks, 5 px wide (before emboldening), for rows 0-1 above the x-height.
_ACCENT = {'grave': ['.#...', '..#..'], 'acute': ['...#.', '..#..'],
           'circ': ['..#..', '.#.#.'], 'trema': ['.....', '#..#.']}
_COMPOSE = {'à': ('a', 'grave'), 'â': ('a', 'circ'), 'ä': ('a', 'trema'),
            'é': ('e', 'acute'), 'è': ('e', 'grave'), 'ê': ('e', 'circ'), 'ë': ('e', 'trema'),
            'î': ('ı', 'circ'), 'ï': ('ı', 'trema'), 'ô': ('o', 'circ'), 'ö': ('o', 'trema'),
            'ù': ('u', 'grave'), 'û': ('u', 'circ'), 'ü': ('u', 'trema')}
_CAPS_ACCENT = {'À': ('A', 'grave'), 'Â': ('A', 'circ'), 'É': ('E', 'acute'),
                'È': ('E', 'grave'), 'Ê': ('E', 'circ'), 'Î': ('I', 'circ'),
                'Ô': ('O', 'circ'), 'Ç': ('C', None), 'Œ': (None, None)}
# Hand-drawn 8 px glyphs (not emboldened).
_DRAWN = {
    'œ': ['........', '........', '.##.##..', '#..#..#.', '#..####.', '#..#....', '.##.###.', '........'],
    'Œ': ['.######.', '##.##...', '##.##...', '##.####.', '##.##...', '##.##...', '.######.', '........'],
    'Ç': ['..####..', '.##..##.', '##......', '##......', '.##..##.', '..####..', '...##...', '..##....'],
    '’': ['...##...', '...##...', '....#...', '...#....', '........', '........', '........', '........'],
    '…': ['........', '........', '........', '........', '........', '........', '##.##.##', '........'],
    '«': ['........', '........', '..#..#..', '.#..#...', '#..#....', '.#..#...', '..#..#..', '........'],
    '»': ['........', '........', '#..#....', '.#..#...', '..#..#..', '.#..#...', '#..#....', '........'],
    'm': ['........', '........', '######..', '##.#.##.', '##.#.##.', '##.#.##.', '##.#.##.', '........'],
    'w': ['........', '........', '##.#.##.', '##.#.##.', '##.#.##.', '##.#.##.', '.##.##..', '........'],
    'ç': ['........', '........', '..####..', '.##.....', '.##.....', '.##.....', '..####..', '...##...'],
    '☆': ['...#....', '...#....', '#######.', '.#####..', '..###...', '.##.##..', '##...##.', '........'],
}


def _spleen():
    import os
    from latinfont import load_bdf
    here = os.path.dirname(os.path.abspath(__file__))
    return load_bdf(os.path.join(here, '..', 'third_party', 'spleen', 'spleen-5x8.bdf'))


def _bold5(rows5):
    """5-bit rows -> 8 px rows: emboldened one pixel right, placed at columns 1-6."""
    return [((r << 1) | r) << 1 for r in rows5]


def _bits(s):
    return int(s.replace('#', '1').replace('.', '0'), 2)


def glyph_rows(ch, game_tile):
    """8 rows of 8-bit masks (MSB left) for a new glyph. game_tile(code) gives a game
    glyph's masks (used for accented capitals)."""
    if ch in _DRAWN:
        return [_bits(r) for r in _DRAWN[ch]]
    sp = _spleen()
    if ch in _COMPOSE:
        base, acc = _COMPOSE[ch]
        rows = [r >> 3 for r in sp[ord('i' if base == 'ı' else base)][1]]
        if base == 'ı':
            rows[0] = rows[1] = 0
        rows[0], rows[1] = _bits(_ACCENT[acc][0]), _bits(_ACCENT[acc][1])
        return _bold5(rows)
    if ch in _CAPS_ACCENT:
        base, acc = _CAPS_ACCENT[ch]
        g = game_tile(0x21 + ord(base) - 65)
        body = g[0:3] + g[4:7]          # the 7-row capital squeezed to 6 rows
        mark = _bold5([_bits(_ACCENT[acc][1])])[0]
        return [mark] + body + [0]
    return _bold5([r >> 3 for r in sp[ord(ch)][1]])


def tile_bytes(rows):
    """32-byte PCE 4bpp tile: glyph pixels coloured by SHADE, background BG."""
    px = [[(SHADE[y] if (rows[y] >> (7 - x)) & 1 else BG) for x in range(8)] for y in range(8)]
    out = bytearray(32)
    for y in range(8):
        for plane in range(4):
            v = 0
            for x in range(8):
                v |= ((px[y][x] >> plane) & 1) << (7 - x)
            out[(plane // 2) * 16 + 2 * y + (plane & 1)] = v
    return bytes(out)


def game_masks(font, code):
    """Glyph masks of a game tile (font = sector-74 bytes): pixels not background."""
    d = font[32 * code:32 * code + 32]
    rows = []
    for y in range(8):
        p = [d[2 * y], d[2 * y + 1], d[16 + 2 * y], d[16 + 2 * y + 1]]
        m = 0
        for x in range(8):
            v = sum(((p[k] >> (7 - x)) & 1) << k for k in range(4))
            m |= (v != BG) << (7 - x)
        rows.append(m)
    return rows


def build_tiles(font):
    """Copy of the font (sector-74 bytes) with the Latin glyphs written in."""
    out = bytearray(font)
    codes = latin_codes()
    for ch, c in codes.items():
        if c < 0x41 or ch == ' ':
            continue
        out[32 * c:32 * c + 32] = tile_bytes(glyph_rows(ch, lambda k: game_masks(font, k)))
    return bytes(out)
