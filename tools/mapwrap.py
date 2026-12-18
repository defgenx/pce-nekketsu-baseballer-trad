"""Wrap translated map-script text into the 28-character x 3-line dialogue window.

Translations keep the JP control tokens ({10:57} speaker codes, {FE} page, {FD} line,
{W885C}) and leave line filling to wrap(): words flow into 28-character lines, three
lines per page; an explicit {FE} or {FD} is kept. See docs/NOTES.md (format 6).
"""
import re

WIDTH, LINES = 28, 3
TOKEN = re.compile(r'\{[^}]*\}')
CTRL = re.compile(r'\{1[0-9A-F]:[0-9A-F]{2}\}')


def tokens(text):
    out, k = [], 0
    for m in TOKEN.finditer(text):
        if m.start() > k:
            out.append(text[k:m.start()])
        out.append(m.group())
        k = m.end()
    if k < len(text):
        out.append(text[k:])
    return out


def controls(text):
    """Control codes with where they sit: 'page' (message or page start) or 'line'."""
    out, where = [], 'page'
    for t in tokens(text):
        if CTRL.fullmatch(t):
            out.append((t, where))
        elif t == '{FE}':
            where = 'page'
        elif t == '{FD}':
            where = 'line'
        else:
            where = 'mid'
    return out


NBSP = '\u00a0'


def _words(text):
    """Split on spaces; French spacing before ?!:;» and after « never breaks."""
    text = re.sub(r' ([?!:;»])', NBSP + r'\1', text)
    text = re.sub(r'« ', '«' + NBSP, text)
    return [w for w in text.split(' ') if w]


def _flow(words):
    """Greedy line fill; a word longer than a line is cut."""
    lines, cur = [], ''
    for w in words:
        while len(w) > WIDTH:
            if cur:
                lines.append(cur)
                cur = ''
            lines.append(w[:WIDTH])
            w = w[WIDTH:]
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= WIDTH:
            cur += ' ' + w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def wrap(text):
    """Return the token list to encode: text lines, '{FD}', '{FE}', controls, raw words."""
    out, line_no = [], 0
    pending = []          # words of the current run of text

    def flush():
        nonlocal line_no
        if not pending:
            return
        lines = [l.replace(NBSP, ' ') for l in _flow(_words(' '.join(pending)))]
        pending.clear()
        for k, l in enumerate(lines):
            if k:
                if line_no + 1 >= LINES:
                    out.append('{FE}')
                    line_no = 0
                else:
                    out.append('{FD}')
                    line_no += 1
            out.append(l)

    for t in tokens(text):
        if t == '{FE}':
            flush()
            out.append(t)
            line_no = 0
        elif t == '{FD}':
            flush()
            if line_no + 1 >= LINES:
                out.append('{FE}')
                line_no = 0
            else:
                out.append(t)
                line_no += 1
        elif t.startswith('{'):
            flush()
            out.append(t)
        else:
            pending.append(t)
    flush()
    return out


def problems(jp, tr):
    """Layout problems of translation tr against the JP message."""
    out = []
    if controls(jp) != controls(tr):
        out.append('control codes differ: %s vs %s' % (controls(jp), controls(tr)))
    jt, tt = tokens(jp), tokens(tr)
    if (jt[-1] if jt else '') in ('{FE}', '{FD}') and (tt[-1] if tt else '') != jt[-1]:
        out.append('must end with %s' % jt[-1])
    if '{W885C}' in jp and '{W885C}' not in tr:
        out.append('keep {W885C}')
    return out
