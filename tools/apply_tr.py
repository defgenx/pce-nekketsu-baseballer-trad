#!/usr/bin/env python3
"""Merge a translation TSV (id<TAB>en<TAB>fr) into strings.json.

Usage: apply_tr.py strings.json translations.tsv
Lines starting with # are comments. In en/fr, \\n means a line break and ~ means
no text.
"""
import json
import sys


def main():
    path, tsv = sys.argv[1], sys.argv[2]
    strings = json.load(open(path))
    by_id = {s['id']: s for s in strings}
    n = 0
    for line in open(tsv, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line or line.startswith('#'):
            continue
        sid, en, fr = line.split('\t')
        s = by_id[int(sid)]
        s['empty'] = en == '~' and fr == '~'
        s['en'] = '' if en == '~' else en.replace('\\n', '\n')
        s['fr'] = '' if fr == '~' else fr.replace('\\n', '\n')
        n += 1
    json.dump(strings, open(path, 'w'), ensure_ascii=False, indent=1)
    done = sum(1 for s in strings if (s['en'] and s['fr']) or s.get('empty'))
    print(f'{n} applied; {done}/{len(strings)} strings translated')


if __name__ == '__main__':
    main()
