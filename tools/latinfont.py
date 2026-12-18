"""Latin glyphs for the pair font: Spleen 6x12 (12x12 cells) and 8x16 (16x16 cells).

Each System Card glyph cell shows two Latin characters side by side. glyph(ch, size)
returns a list of row bitmasks, MSB = leftmost pixel, `size` rows of `size // 2` bits.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SPLEEN = os.path.join(HERE, '..', 'third_party', 'spleen')

# Glyphs Spleen 6x12 lacks, drawn here (6 px wide, 12 rows).
EXTRA_6x12 = {
    'œ': ['......', '......', '......', '.##.#.', '#..#.#', '#..###', '#..#..',
          '#..#..', '.##.##', '......', '......', '......'],
    '’': ['......', '..##..', '..##..', '...#..', '..#...', '......', '......',
          '......', '......', '......', '......', '......'],
    '…': ['......', '......', '......', '......', '......', '......', '......',
          '......', '#.#.#.', '......', '......', '......'],
    'Œ': ['......', '.#####', '#..#..', '#..#..', '#..###', '#..#..', '#..#..',
          '#..#..', '.#####', '......', '......', '......'],
    '☆': ['......', '..#...', '..#...', '#####.', '.###..', '.#.#..', '#...#.',
          '......', '......', '......', '......', '......'],
}
EXTRA_8x16 = {}


def load_bdf(path):
    glyphs, cur, rows, bbx = {}, None, None, None
    with open(path, encoding='latin-1') as f:
        for line in f:
            p = line.split()
            if not p:
                continue
            if p[0] == 'ENCODING':
                cur = int(p[1])
            elif p[0] == 'BBX':
                bbx = tuple(int(x) for x in p[1:5])
            elif p[0] == 'BITMAP':
                rows = []
            elif p[0] == 'ENDCHAR':
                glyphs[cur] = (bbx, rows)
                rows = None
            elif rows is not None:
                rows.append(int(p[0], 16))
    return glyphs


_cache = {}


def _font(size):
    if size not in _cache:
        name = {12: 'spleen-6x12.bdf', 16: 'spleen-8x16.bdf'}[size]
        _cache[size] = load_bdf(os.path.join(SPLEEN, name))
    return _cache[size]


def glyph(ch, size):
    """Rows of a `size//2`-wide, `size`-tall glyph for character ch."""
    w = size // 2
    extra = EXTRA_6x12 if size == 12 else EXTRA_8x16
    if ch in extra:
        return [int(r.replace('#', '1').replace('.', '0'), 2) for r in extra[ch]]
    g = _font(size).get(ord(ch))
    if g is None:
        raise KeyError('no %dpx glyph for %r' % (size, ch))
    (bw, bh, bx, by), rows = g
    # Spleen BDFs use full-cell bitmaps; rows are byte-padded on the right.
    pad = ((bw + 7) // 8) * 8
    out = [r >> (pad - w) for r in rows]
    assert len(out) == size, (ch, size, len(out))
    return out


def cell(pair, size):
    """Glyph rows for a two-character cell: list of `size` ints, `size` bits wide."""
    a, b = (pair + ' ')[:2]
    ga, gb = glyph(a, size), glyph(b, size)
    w = size // 2
    return [(ga[y] << w) | gb[y] for y in range(size)]
