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
