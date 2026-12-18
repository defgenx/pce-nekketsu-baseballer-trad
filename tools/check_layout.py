#!/usr/bin/env python3
"""Check EN/FR layout: lab script against the Japanese template, quiz line widths.

Usage: check_layout.py strings.json
Per line: at most 18 Latin chars (9 cells x 2). Every run of 3+ full-width spaces
in the JP line is a value slot drawn by the game; the same character range must be
blank in the translation. Page and line counts must match the JP message.
"""
import json
import re
import sys

CODE = re.compile(r'\{[0-9A-F]{2}\}')
WIDTH = 18
QUIZ_WIDTH = 28  # quiz records: 14 cells x 2


def split(msg):
    pages = msg.split('{FD}')
    return [p.split('{FC}') for p in pages]


def slots(jp_line):
    """Runs of 3+ full-width spaces not interrupted by a control code."""
    out = []
    pos = 0
    for part in re.split(r'(\{[0-9A-F]{2}\})', jp_line):
        if CODE.fullmatch(part):
            continue
        for m in re.finditer('\u3000{3,}', part):
            out.append(((pos + m.start()) * 2, (pos + m.end()) * 2))
        pos += len(part)
    return out


def main():
    strings = json.load(open(sys.argv[1]))
    bad = 0
    for s in strings:
        if s['fmt'] != 'be':
            continue
        jp = split(s['jp'])
        for lang in ('en', 'fr'):
            if not s[lang]:
                continue
            tr = split(s[lang])
            if [len(p) for p in tr] != [len(p) for p in jp]:
                print(f"{s['id']} {lang}: shape {[len(p) for p in tr]} != JP {[len(p) for p in jp]}")
                bad += 1
                continue
            for pi, (jpage, tpage) in enumerate(zip(jp, tr)):
                for li, (jl, tl) in enumerate(zip(jpage, tpage)):
                    t = CODE.sub('', tl)
                    if len(t) > WIDTH:
                        print(f"{s['id']} {lang} p{pi} l{li}: {len(t)} chars: {t!r}")
                        bad += 1
                    for a, b in slots(jl):
                        seg = t[a:b] if len(t) > a else ''
                        if seg.strip():
                            print(f"{s['id']} {lang} p{pi} l{li}: slot {a}-{b} not blank: {t!r}")
                            bad += 1
    for s in strings:
        if s['fmt'] not in ('quiz', 'quiz_a'):
            continue
        for lang in ('en', 'fr'):
            lines = s[lang].split('\n')
            if len(lines) != 3:
                print(f"{s['id']} {lang}: {len(lines)} lines, need 3")
                bad += 1
            for li, t in enumerate(lines):
                if len(t) > QUIZ_WIDTH:
                    print(f"{s['id']} {lang} l{li}: {len(t)} chars: {t!r}")
                    bad += 1
    print('problems:', bad)


if __name__ == '__main__':
    main()
