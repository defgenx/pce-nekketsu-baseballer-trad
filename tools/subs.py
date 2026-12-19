"""Cutscene subtitles: runtime (tools/subs.s), font, cue blocks and hooks.

build(iso, lang) returns {absolute iso offset: bytes} for build.py to write. Design and
formats: docs/NOTES.md ("Cutscene subtitles"). Source text: tr/subs.tsv.
SUBS_MAME=1 makes a MAME test build: never a release (see NOTES).
"""
import os

import asm6280
import latinfont

HERE = os.path.dirname(os.path.abspath(__file__))
SECTOR = 2048
PROGRAM_SECTOR, PROGRAM_BANK = 34, 0x68
CLIP_TABLE = (35, 0xF0, 29, 50)          # sector, first entry, entry size, entries
SUB_SECTOR, SUB_END = 37678, 37828       # free tail of the data track
FPS = 7159090.5 / (455 * 263)
LEAD, TAIL, MIN_LEN = 3, 12, 72          # frames: show early, linger, shortest cue
WHISPER_LATE = 0.25                      # s: speech starts this long after Whisper's start (NOTES)
LINE_W = 236                             # pixels per line (30 tiles = 240)

HOOK_ORG, CODE_ORG, CODE_BANK = 0x5CF3, 0xD1CC, 0x68
HOOK_END, CODE_END = 0x6000, 0xE000
FONT_BANK, FONT_ORG, FONT_END = 0x71, 0x9000, 0xA000
CUE_BANK, CUEBUF, CUEBUF_MAX = 0x87, 0xA000, 0x2000
VTA, VTB = 0x7A0, 0x3A0                  # VRAM storage tiles, tried in this order
TABLE_ORG = 0x9A00                       # storage and band tables, after the font
RENDERBUF = TABLE_ORG - 30 * 32            # the cue being drawn (NTILES tiles, tools/subs.s)
VSYNC_HOOK = (0x69, 0x0107, bytes([0x4C, 0xA5, 0x42]))   # JMP $42A5
PLAY_CALL = (0x6E, 0x0267, bytes([0x20, 0x3F, 0xE0]))    # JSR AD_CPLAY


def bank_offset(bank, off):
    return (PROGRAM_SECTOR + (bank - PROGRAM_BANK) * 4) * SECTOR + off


def read_tsv(path):
    rows = []
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line or line.startswith('#'):
            continue
        clip, start, end, en, fr = line.split('\t')
        rows.append({'clip': int(clip), 'start': float(start), 'end': float(end),
                     'en': en, 'fr': fr})
    return rows


class Font:
    """Proportional 6x12 glyphs: rows left-aligned in a byte, advance = ink + 1."""

    def __init__(self, chars):
        self.chars = sorted(set(chars) - {' '})
        self.index, self.width, self.rows = {' ': 0}, [3], [[0] * 12]
        for ch in self.chars:
            rows = latinfont.glyph(ch, 12)
            if rows is None:
                raise ValueError('no glyph for %r' % ch)
            ink = 0
            for r in rows:
                ink |= r
            cols = [c for c in range(6) if ink & (0x20 >> c)]
            left, right = cols[0], cols[-1]
            self.index[ch] = len(self.width)
            self.width.append(right - left + 2)
            self.rows.append([((r << 2) << left) & 0xFF for r in rows])

    def measure(self, text):
        return sum(self.width[self.index[c]] for c in text) - 1

    def data(self):
        """FONT_W, FONT_LO, FONT_HI tables then the rows, at FONT_ORG."""
        n = len(self.width)
        rows_at = FONT_ORG + 3 * n
        lo = [(rows_at + 12 * i) & 0xFF for i in range(n)]
        hi = [(rows_at + 12 * i) >> 8 for i in range(n)]
        out = bytes(self.width) + bytes(lo) + bytes(hi)
        for r in self.rows:
            out += bytes(r)
        if FONT_ORG + len(out) > FONT_END:
            raise ValueError('font too big: %d bytes' % len(out))
        return out, {'FONT_W': FONT_ORG, 'FONT_LO': FONT_ORG + n, 'FONT_HI': FONT_ORG + 2 * n}


def _bpen(word, nxt=''):
    """Cost of a break after word: none at a sentence end, some at a comma, most elsewhere,
    more inside a name ("Baseball Noir")."""
    if word[-1] in '.!?':
        return 0
    if word[-1] in ',;:':
        return 1
    return 5 if word[:1].isupper() and nxt[:1].isupper() else 3


def _lines(words, font):
    """One line, or the two-line split with the shortest longer line; None if neither fits."""
    if font.measure(' '.join(words)) <= LINE_W:
        return [' '.join(words)]
    best = None
    for i in range(1, len(words)):
        a, b = ' '.join(words[:i]), ' '.join(words[i:])
        wa, wb = font.measure(a), font.measure(b)
        if wa <= LINE_W and wb <= LINE_W:
            cost = max(wa, wb) + 25 * _bpen(words[i - 1], words[i])
            if best is None or cost < best[0]:
                best = (cost, [a, b])
    return best and best[1]


def pages(text, font):
    """Screens of one or two lines: the fewest screens, then balanced widths, then breaks
    at punctuation."""
    words = text.split(' ')
    for w in words:
        if font.measure(w) > LINE_W:
            raise ValueError('word too wide: %r' % w)
    n = len(words)
    fits = [[_lines(words[i:j], font) for j in range(n + 1)] for i in range(n)]
    for count in range(1, n + 1):
        # best[k][j]: (cost, cuts) for words[:j] in k screens
        best = [{0: (0, [])}] + [{} for _ in range(count)]
        for k in range(1, count + 1):
            for j in range(k, n + 1):
                for i, (c, cuts) in best[k - 1].items():
                    if i >= j or not fits[i][j]:
                        continue
                    w = font.measure(' '.join(words[i:j]))
                    cost = c + w * w + (20000 * _bpen(words[j - 1], words[j]) if j < n else 0)
                    if j not in best[k] or cost < best[k][j][0]:
                        best[k][j] = (cost, cuts + [(i, j)])
        if n in best[count]:
            return [fits[i][j] for i, j in best[count][n][1]]
    raise ValueError('cannot lay out %r' % text)


def cues_for(rows, lang, font):
    """(start frame, end frame, [lines]) per screen, in start order."""
    out = []
    for r in rows:
        screens = pages(r[lang], font)
        total = sum(len(' '.join(p)) for p in screens)
        t = min(r['start'] + WHISPER_LATE, max(r['start'], r['end'] - 0.5))
        span = r['end'] - t
        for p in screens:
            share = span * len(' '.join(p)) / total
            out.append([round(t * FPS) - LEAD, round((t + share) * FPS) + TAIL, p])
            t += share
    out.sort(key=lambda c: c[0])
    for a, b in zip(out, out[1:]):
        a[1] = max(a[1], a[0] + MIN_LEN)
        a[1] = min(a[1], b[0])
    if out:
        out[-1][1] = max(out[-1][1], out[-1][0] + MIN_LEN)
    for c in out:
        c[0] = max(c[0], 0)
    return out


def encode_cue(start, end, lines, font):
    payload = bytearray([0 if len(lines) == 2 else 1])
    for i, line in enumerate(lines):
        payload.append((240 - font.measure(line)) // 2)
        payload += bytes(font.index[c] + 2 for c in line)
        payload.append(1 if i + 1 < len(lines) else 0)
    if len(payload) > 250:
        raise ValueError('cue too long: %r' % lines)
    return start.to_bytes(2, 'little') + end.to_bytes(2, 'little') + bytes([len(payload)]) + payload


def clip_sectors(iso):
    sec, first, size, count = CLIP_TABLE
    table = iso[sec * SECTOR:(sec + 1) * SECTOR]
    out = []
    for k in range(count):
        r = table[first + size * k:first + size * k + 10]
        if r[0] != 2 or r[1] != 1:
            raise ValueError('clip %d: not an AD_CPLAY record' % k)
        out.append(int.from_bytes(r[2:5], 'big') + int.from_bytes(r[8:10], 'big'))
    return out


def table_source(clips):
    """Source for subs.s: the clip table (bank $69) and the storage and band tables."""
    def db(name, values):
        return '%s: .db %s\n' % (name, ','.join('$%02X' % v for v in values))

    head = 'NCLIPS = %d\n' % len(clips)
    head += db('clip_hi', [c[0] >> 16 for c in clips])
    head += db('clip_mid', [(c[0] >> 8) & 0xFF for c in clips])
    head += db('clip_lo', [c[0] & 0xFF for c in clips])
    head += db('sub_hi', [c[1] >> 16 for c in clips])
    head += db('sub_mid', [(c[1] >> 8) & 0xFF for c in clips])
    head += db('sub_lo', [c[1] & 0xFF for c in clips])
    head += db('sub_cnt', [c[2] for c in clips])
    # The BAT is 64 x 64 entries; quadrant q (bit 0: column 32 on, bit 1: row 32 on) is on
    # screen when BXR / 256 and BYR / 256 match it. Per q: BAT row 23 and the band's 4 rows
    # (rows 24-27, columns 1-30). Per storage set: 30 tiles, 15 pairs of adjacent ones (32
    # VRAM words each): sets 0-3 are BAT rows 0-6 and 24-31 of quadrant 0-3, used as tiles;
    # 4 and 5 are VTA and VTB.
    def origin(q):
        return (q >> 1) * 32 * 64 + (q & 1) * 32
    sent = [origin(q) + 23 * 64 for q in range(4)]
    band = [origin(q) + (24 + r) * 64 + 1 for q in range(4) for r in range(4)]
    tiles = []
    for k in range(4):
        for r in list(range(7)) + list(range(24, 32)):
            first = (origin(k) + r * 64) // 16
            tiles += [first, first + 1]
    for base in (VTA, VTB):
        tiles += list(range(base, base + 30))
    src = '        .org TABLE_ORG\n'
    src += db('sent_lo', [a & 0xFF for a in sent])
    src += db('sent_hi', [a >> 8 for a in sent])
    src += db('band_lo', [a & 0xFF for a in band])
    src += db('band_hi', [a >> 8 for a in band])
    src += db('tile_n', [t & 0xFF for t in tiles])
    src += db('tile_nh', [t >> 8 for t in tiles])
    src += db('tile_lo', [(t * 16) & 0xFF for t in tiles])
    src += db('tile_hi', [(t * 16) >> 8 for t in tiles])
    return head, src


def build(iso, lang, tsv=os.path.join(HERE, '..', 'tr', 'subs.tsv')):
    rows = read_tsv(tsv)
    font = Font(''.join(r[lang] for r in rows))
    font_bytes, font_syms = font.data()
    sectors = clip_sectors(iso)
    out, clips = {}, []
    sub = SUB_SECTOR
    for k in sorted({r['clip'] for r in rows}):
        block = bytearray(b'SB')
        for start, end, lines in cues_for([r for r in rows if r['clip'] == k], lang, font):
            block += encode_cue(start, end, lines, font)
        block += b'\xff\xff'
        if len(block) > CUEBUF_MAX:
            raise ValueError('clip %d: %d bytes of cues' % (k, len(block)))
        n = -(-len(block) // SECTOR)
        if sub + n > SUB_END:
            raise ValueError('no disc space left for clip %d' % k)
        out[sub * SECTOR] = bytes(block) + bytes(n * SECTOR - len(block))
        clips.append((sectors[k], sub, n))
        sub += n

    consts = dict(font_syms, RENDERBUF=RENDERBUF, HOOK_ORG=HOOK_ORG, CODE_ORG=CODE_ORG, TABLE_ORG=TABLE_ORG, CODE_BANK=CODE_BANK,
                  FONT_BANK=FONT_BANK, CUE_BANK=CUE_BANK, CUEBUF=CUEBUF, VTA=VTA, VTB=VTB, LOSTWAIT=30, QUIET=8, GIVEUP=3,
                  STICKY=0xFF if os.environ.get('SUBS_MAME') else 0)
    head, tables = table_source(clips)
    source = open(os.path.join(HERE, 'subs.s')).read().replace('; @CLIPS', head) + '\n' + tables
    sections, syms = asm6280.Assembler(consts).assemble(source)
    for org, data in sections:
        if org == HOOK_ORG:
            bank, end = 0x69, HOOK_END
            at = bank_offset(bank, org - 0x4000)
        elif org == TABLE_ORG:
            bank, end = FONT_BANK, FONT_END
            at = bank_offset(bank, org - 0x8000)
        else:
            bank, end = CODE_BANK, CODE_END
            at = bank_offset(bank, org - 0xC000)
        if org + len(data) > end:
            raise ValueError('section $%04X: %d bytes over' % (org, org + len(data) - end))
        if iso[at:at + len(data)] != b'\xff' * len(data):
            raise ValueError('section $%04X: target not free' % org)
        out[at] = bytes(data)
    if FONT_ORG + len(font_bytes) > RENDERBUF:
        raise ValueError('font: %d bytes over' % (FONT_ORG + len(font_bytes) - RENDERBUF))
    at = bank_offset(FONT_BANK, FONT_ORG - 0x8000)
    if iso[at:at + len(font_bytes)] != b'\xff' * len(font_bytes):
        raise ValueError('font target not free')
    out[at] = font_bytes

    for (bank, off, old), target in ((VSYNC_HOOK, syms['vs_entry']), (PLAY_CALL, syms['play_entry'])):
        at = bank_offset(bank, off)
        if iso[at:at + 3] != old:
            raise ValueError('hook at bank $%02X +$%04X changed' % (bank, off))
        out[at] = bytes([old[0], target & 0xFF, target >> 8])

    code = sum(len(d) for o, d in sections if o == CODE_ORG)
    tables = sum(len(d) for o, d in sections if o == TABLE_ORG)
    hook = sum(len(d) for o, d in sections if o == HOOK_ORG)
    report = {'subtitle clips': len(clips), 'subtitle sectors': sub - SUB_SECTOR,
              'subtitle code': '%d+%d+%d B' % (hook, code, tables), 'subtitle font': '%d glyphs, %d B' % (len(font.width), len(font_bytes))}
    if os.environ.get('SUBS_MAME'):
        report['VARS'] = hex(PROGRAM_BANK * 0x2000 + syms['st_state'] - 0xC000)   # mame/substest.lua
    return out, report


def check(tsv=os.path.join(HERE, '..', 'tr', 'subs.tsv')):
    """Lay out every line in both languages; return a list of problems."""
    rows, problems = read_tsv(tsv), []
    for lang in ('en', 'fr'):
        font = Font(''.join(r[lang] for r in rows))
        for k in sorted({r['clip'] for r in rows}):
            clip = [r for r in rows if r['clip'] == k]
            for r in clip:
                if r['end'] <= r['start']:
                    problems.append('%s clip %d at %.2f: end before start' % (lang, k, r['start']))
            try:
                cues = cues_for(clip, lang, font)
                size = 4 + sum(len(encode_cue(a, b, ls, font)) for a, b, ls in cues)
            except ValueError as e:
                problems.append('%s clip %d: %s' % (lang, k, e))
                continue
            if size > CUEBUF_MAX:
                problems.append('%s clip %d: %d bytes of cues' % (lang, k, size))
            for a, b, ls in cues:
                if b - a < 30:
                    problems.append('%s clip %d: %r shows %d frames' % (lang, k, ls, b - a))
    return problems


if __name__ == '__main__':
    import sys
    found = check(*sys.argv[1:])
    for p in found:
        print(p)
    print('%d problems' % len(found))
