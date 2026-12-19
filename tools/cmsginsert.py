"""Rebuild the commentary data of the battle file (disc sector 566, loaded at $8000).

Each translated message is cut at its commands and {FD}; the text pieces become the
dictionary entries (pair-font words), so the dictionary is rebuilt from the messages.
Entries 0x61/0x62 stay the team words that commands 82/85 print. The enemy and boss
name tables (format sjtab) are rebuilt too. Code loads the dictionary, enemy and boss
table addresses as immediates (DICT_REFS ...); they are patched to the new tables.
See docs/NOTES.md (format 2).
"""
import re

SECTOR = 2048
FILE_SECTOR = 566
ORG = 0x8000
MSG_TABLE = 0x8675          # 50 pointers; kept in place
DATA = (0x86D9, 0x9314)     # messages, dictionary and name tables, rewritten
TAIL = (0x9DB0, 0xA000)     # FF padding at the end of the 8 KB
TEAM_WORDS = (0x61, 0x62)
MAX_ENTRY = 0x7F
CMDS = {'NAME': 0x81, 'TEAM': 0x82, 'THING': 0x83, 'NUM': 0x84, 'FOE_TEAM': 0x85,
        'NUM2': 0x86, 'C7': 0x87, 'C8': 0x88}
# (lo operand, hi operand) of each LDA #imm that loads a table address.
DICT_REFS = [(0x8194, 0x8198), (0x81F5, 0x81F9)]
ENEMY_REFS = [(0x8261, 0x8265)]
BOSS_REFS = [(0x827E, 0x8282)]
NAME_TABLES = {0x8BF2: ENEMY_REFS, 0x8FA8: BOSS_REFS}


def tokens(text):
    return [t for t in re.split(r'(\{[A-Z0-9_]+\})', text) if t]


def _cost(pieces):
    """Dictionary bytes (pointer + pair-padded text per distinct piece) plus one index
    byte per use."""
    distinct = {p for ps in pieces.values() for p in ps}
    uses = sum(len(ps) * n for ps, n in zip(pieces.values(), _cost.weights))
    return sum(2 + 2 * ((len(p) + 1) // 2) for p in distinct) + uses


def split_segments(segs, max_entries):
    """Cut text segments into shared pieces to shrink the dictionary.

    segs maps segment -> number of uses. Every piece but a segment's last has even
    length, so pair cells stay aligned across pieces (an odd last piece gets the usual
    pad space). Greedy: repeatedly take the substring whose extraction saves most.
    """
    pieces = {t: [t] for t in segs}
    _cost.weights = [segs[t] for t in pieces]
    best = _cost(pieces)
    while True:
        cands = set()
        for ps in pieces.values():
            for p in ps:
                for i in range(0, len(p), 2):
                    for j in range(i + 4, len(p) + 1):
                        if (j - i) % 2 == 0 or j == len(p):
                            cands.add(p[i:j])
        winner = None
        for c in sorted(cands):     # fixed order: ties must not depend on hashing
            trial = {}
            hits = 0
            for t, ps in pieces.items():
                out = []
                for k, p in enumerate(ps):
                    i = p.find(c)
                    while i >= 0 and i % 2:
                        i = p.find(c, i + 1)
                    last = k == len(ps) - 1
                    if i < 0 or (i + len(c) < len(p) and len(c) % 2) or \
                            (i + len(c) == len(p) and len(c) % 2 and not last):
                        out.append(p)
                        continue
                    hits += 1
                    out += [x for x in (p[:i], c, p[i + len(c):]) if x]
                trial[t] = out
            if hits < 2:
                continue
            n = len({p for ps in trial.values() for p in ps})
            cost = _cost(trial)
            if cost < best and n <= max_entries:
                best, winner = cost, trial
        if winner is None:
            return pieces
        pieces = winner


def build(file8k, strings, lang, font):
    b = bytearray(file8k)
    msgs = sorted((s for s in strings if s['fmt'] == 'cmsg'), key=lambda s: s['id'])
    words = {s['index']: s for s in strings if s['fmt'] == 'dict'}
    assert len(msgs) == 50 and all(s[lang] for s in msgs), 'all 50 messages need text'

    entries = {}
    for k in TEAM_WORDS:
        entries[k] = font.encode_line(words[k][lang])
    seg_index = {}
    free = iter(k for k in range(1, MAX_ENTRY + 1) if k not in TEAM_WORDS)
    uses = {}
    for s in msgs:
        for t in tokens(s[lang]):
            if not t.startswith('{'):
                uses[t] = uses.get(t, 0) + 1
    pieces = split_segments(uses, MAX_ENTRY - len(TEAM_WORDS))
    blobs = []
    for s in msgs:
        out = bytearray()
        for t in tokens(s[lang]):
            if t == '{FD}':
                out.append(0xFD)
            elif t.startswith('{'):
                out.append(CMDS[t[1:-1]])
            else:
                for p in pieces[t]:
                    if p not in seg_index:
                        k = next(free, None)
                        if k is None:
                            raise OverflowError('commentary: more than %d text pieces'
                                                % MAX_ENTRY)
                        seg_index[p] = k
                        entries[k] = font.encode_line(p)
                    out.append(seg_index[p])
        out += b'\xFE\xFF'      # end page, end message: the copy at $803E stops only at FF
        blobs.append(bytes(out))

    region = bytearray()
    here = DATA[0]

    def place(data):
        nonlocal here
        at = here
        region.extend(data)
        here += len(data)
        return at

    # Messages are pointed to one by one; the dictionary pool and name tables must each
    # stay contiguous (lengths come from the next pointer). Messages spill into the FF
    # tail only when the data region is full (docs/NOTES.md).
    tail = bytearray()
    need = _fixed_size(file8k, strings, lang, entries, font)
    room = DATA[1] - DATA[0] - need
    for k, blob in enumerate(blobs):
        if len(blob) <= room:
            room -= len(blob)
            _put(b, MSG_TABLE + 2 * k, place(blob))
        elif TAIL[0] + len(tail) + len(blob) <= TAIL[1]:
            _put(b, MSG_TABLE + 2 * k, TAIL[0] + len(tail))
            tail += blob
        else:
            raise OverflowError('commentary: no room for message %d' % k)
    # Dictionary: pointer table (n + 1 entries, length from the next pointer) + pool.
    n = max(entries) + 1
    pool = [entries.get(k, b'') for k in range(n)]
    table_at = here
    ptr = table_at + 2 * (n + 1)
    tab = bytearray()
    for e in pool + [b'']:
        tab += bytes([ptr & 0xFF, ptr >> 8])
        ptr += len(e)
    place(bytes(tab))
    place(b''.join(pool))
    for lo, hi in DICT_REFS:
        b[lo - ORG], b[hi - ORG] = table_at & 0xFF, table_at >> 8

    for old, refs in NAME_TABLES.items():
        rows = {s['index']: s for s in strings
                if s['fmt'] == 'sjtab' and s['sector'] == FILE_SECTOR and s['table'] == old}
        count = _table_len(file8k, old)
        names = []
        for k in range(count - 1):
            s = rows.get(k)
            if s is None:
                names.append(b'')
            elif s[lang]:
                names.append(font.encode_line(s[lang]))
            else:
                a = s['abs'] - FILE_SECTOR * SECTOR
                names.append(bytes(file8k[a:a + s['cap']]))
        size = 2 * count + sum(len(x) for x in names)
        if here + size <= DATA[1]:
            at = here
        elif TAIL[0] + len(tail) + size <= TAIL[1]:
            at = TAIL[0] + len(tail)
        else:
            raise OverflowError('commentary: no room for name table %04X' % old)
        ptr = at + 2 * count
        block = bytearray()
        for x in names + [b'']:
            block += bytes([ptr & 0xFF, ptr >> 8])
            ptr += len(x)
        block += b''.join(names)
        if at == here:
            place(bytes(block))
        else:
            tail += block
        for lo, hi in refs:
            b[lo - ORG], b[hi - ORG] = at & 0xFF, at >> 8

    if here > DATA[1]:
        raise OverflowError('commentary: data needs %d bytes, has %d'
                            % (here - DATA[0], DATA[1] - DATA[0]))
    b[DATA[0] - ORG:DATA[1] - ORG] = bytes(region) + b'\xff' * (DATA[1] - here)
    b[TAIL[0] - ORG:TAIL[0] - ORG + len(tail)] = tail
    return bytes(b), {'data': here - DATA[0], 'room': DATA[1] - DATA[0],
                      'tail': len(tail), 'entries': len(entries)}


def _fixed_size(file8k, strings, lang, entries, font):
    """Bytes of the dictionary and both name tables."""
    n = max(entries) + 1
    size = 2 * (n + 1) + sum(len(e) for e in entries.values())
    for old in NAME_TABLES:
        rows = {s['index']: s for s in strings
                if s['fmt'] == 'sjtab' and s['sector'] == FILE_SECTOR and s['table'] == old}
        count = _table_len(file8k, old)
        size += 2 * count
        for k in range(count - 1):
            s = rows.get(k)
            if s is not None:
                size += (len(font.encode_line(s[lang])) if s[lang] else s['cap'])
    return size


def _put(b, a, v):
    b[a - ORG] = v & 0xFF
    b[a - ORG + 1] = v >> 8


def _table_len(file8k, t):
    ptrs, a = [], t
    while not ptrs or a < min(ptrs):
        ptrs.append(file8k[a - ORG] | file8k[a - ORG + 1] << 8)
        a += 2
    return len(ptrs)
