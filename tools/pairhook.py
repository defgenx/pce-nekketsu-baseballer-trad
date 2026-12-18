"""Glyph-wrapper hook for pair codes (12x12 cells), built as patches on SSC RAM banks.

The wrapper at $8B45 (bank 0x6C at $8000) jumps here for 12x12 glyphs and, through a
second entry, for 16x16 ones ($BE = 0); pair codes are composed from pairfont planes held
in DATA_BANK, mapped at $A000 (MPR5) for the copy.
Layout and the free regions used are in docs/NOTES.md ("Pair font").
"""
import pairfont as PF

HOOK_BANK, HOOK_OFF, HOOK_ORG = 0x6C, 0x1DF0, 0x9DF0   # 528 free bytes
DATA_BANK, DATA_OFF = 0x70, 0x0AB0                     # up to 0x2000
DATA_ORG = 0xA000 + DATA_OFF
WRAP_12 = 0x8B61        # "LDA $C5 / CMP #$F0": replaced by JMP hook
WRAP_16 = 0x8B49        # "LDA $C4 / STA $F8": replaced by JMP h16 / NOP
ORIG_16 = 0x8B4D        # rest of the BIOS 16x16 fetch
ORIG_SJIS = 0x8B6A      # BIOS 12x12 fetch
ORIG_F0 = 0x8BD2        # fixed custom glyph
ORIG_SHIFT = 0x8B93     # odd-cell shift, then RTS


class Asm:
    def __init__(self, org):
        self.org, self.b, self.labels, self.fix = org, bytearray(), {}, []

    @property
    def pc(self):
        return self.org + len(self.b)

    def label(self, name):
        self.labels[name] = self.pc

    def op(self, *bs):
        self.b += bytes(bs)

    def abs16(self, opcode, target):
        self.b.append(opcode)
        self.fix.append(('abs', len(self.b), target))
        self.b += b'\0\0'

    def branch(self, opcode, target):
        self.b.append(opcode)
        self.fix.append(('rel', len(self.b), target))
        self.b.append(0)

    def link(self):
        for kind, at, t in self.fix:
            v = self.labels[t] if isinstance(t, str) else t
            if kind == 'abs':
                self.b[at:at + 2] = bytes([v & 0xFF, v >> 8])
            else:
                d = v - (self.org + at + 1)
                assert -128 <= d < 128, t
                self.b[at] = d & 0xFF
        return bytes(self.b)


def build(font):
    """Return {(bank, offset): bytes} patches for the hook, its tables and the font data."""
    planes, table = font.planes(), font.table()
    pt = DATA_ORG + len(planes)
    assert DATA_OFF + len(planes) + len(table) <= 0x2000, 'pair table does not fit'

    a = Asm(HOOK_ORG)
    a.op(0xA5, 0xC5)                     # LDA $C5
    a.op(0xC9, 0xE0)                     # CMP #$E0
    a.branch(0x90, 'sjis')               # BCC sjis
    a.op(0xC9, 0xF0)                     # CMP #$F0
    a.branch(0xD0, 'pair')               # BNE pair
    a.abs16(0x4C, ORIG_F0)               # JMP $8BD2
    a.label('sjis')
    a.abs16(0x4C, ORIG_SJIS)             # JMP $8B6A
    a.label('pair')
    a.op(0xC2, 0x62)                     # CLY / CLA
    for _ in range(4):                   # clear the 4 header bytes, as the BIOS path does
        a.op(0x91, 0xC6, 0xC8)           # STA ($C6),Y / INY
    a.op(0xA5, 0xC5, 0x38, 0xE9, 0xE0, 0xAA)   # LDA $C5 / SEC / SBC #$E0 / TAX
    a.op(0xA5, 0xC4, 0x38, 0xE9, 0x40)   # LDA $C4 / SEC / SBC #$40
    a.op(0x64, 0xD1, 0x0A, 0x26, 0xD1)   # STZ $D1 / ASL A / ROL $D1
    a.op(0x18)                           # CLC
    a.abs16(0x7D, 'base_lo')             # ADC base_lo,X
    a.op(0x85, 0xD0, 0xA5, 0xD1)         # STA $D0 / LDA $D1
    a.abs16(0x7D, 'base_hi')             # ADC base_hi,X
    a.op(0x85, 0xD1)                     # STA $D1
    a.op(0x08, 0x78)                     # PHP / SEI
    a.op(0x43, 0x20, 0x48)               # TMA #$20 / PHA
    a.op(0xA9, DATA_BANK, 0x53, 0x20)    # LDA #bank / TAM #$20
    a.op(0xB2, 0xD0, 0x85, 0xD2)         # LDA ($D0) / STA $D2     first glyph
    a.op(0xA0, 0x01, 0xB1, 0xD0, 0x85, 0xD3)   # LDY #1 / LDA ($D0),Y / STA $D3
    for m in ('m1', 'm2'):               # reset the self-modified plane pointers
        a.op(0xA9, DATA_ORG & 0xFF)
        a.abs16(0x8D, m + '+1')
        a.op(0xA9, DATA_ORG >> 8)
        a.abs16(0x8D, m + '+2')
    a.op(0xA0, 0x04)                     # LDY #4
    a.label('row')
    a.op(0xA6, 0xD2)                     # LDX $D2
    a.label('m1')
    a.abs16(0xBD, DATA_ORG)              # LDA plane,X
    a.op(0x85, 0xD0, 0xA6, 0xD3)         # STA $D0 / LDX $D3
    a.label('m2')
    a.abs16(0xBD, DATA_ORG)              # LDA plane,X
    a.op(0x85, 0xD1)                     # STA $D1
    a.op(*[0x4A] * 6)                    # LSR A x6
    a.op(0x05, 0xD0, 0x91, 0xC6, 0xC8)   # ORA $D0 / STA ($C6),Y / INY
    a.op(0xA5, 0xD1, 0x0A, 0x0A)         # LDA $D1 / ASL A / ASL A
    a.op(0x91, 0xC6, 0xC8)               # STA ($C6),Y / INY
    a.op(0x18)                           # CLC
    a.abs16(0xAD, 'm1+1')                # LDA m1+1
    a.op(0x69, PF.PLANE)                 # ADC #128
    a.abs16(0x8D, 'm1+1')
    a.abs16(0x8D, 'm2+1')
    a.abs16(0xAD, 'm1+2')
    a.op(0x69, 0x00)
    a.abs16(0x8D, 'm1+2')
    a.abs16(0x8D, 'm2+2')
    a.op(0xC0, 4 + 2 * PF.ROWS)          # CPY #32
    a.branch(0xD0, 'row')
    a.op(0x68, 0x53, 0x20, 0x28)         # PLA / TAM #$20 / PLP
    a.op(0xA5, 0xBE)                     # LDA $BE
    a.branch(0xD0, 'c12')                # BNE c12
    a.op(0x60)                           # RTS: a 16x16 cell is not shifted
    a.label('c12')
    # $8B93 shifts odd cells right 4 px but only rows 0-11 (bytes 4-27): shift the rest here.
    a.op(0xA5, 0xC3, 0x29, 0x01)         # LDA $C3 / AND #1
    a.branch(0xF0, 'even')               # BEQ even
    a.op(0xA0, 28)                       # LDY #28
    a.label('tail')
    a.op(0xB1, 0xC6, 0x85, 0xD2, 0xC8)   # LDA ($C6),Y / STA $D2 / INY
    a.op(0xB1, 0xC6, 0x85, 0xD3)         # LDA ($C6),Y / STA $D3
    a.op(*[0x46, 0xD2, 0x66, 0xD3] * 4)  # (LSR $D2 / ROR $D3) x4
    a.op(0xA5, 0xD3, 0x91, 0xC6, 0x88)   # LDA $D3 / STA ($C6),Y / DEY
    a.op(0xA5, 0xD2, 0x91, 0xC6)         # LDA $D2 / STA ($C6),Y
    a.op(0xC8, 0xC8)                     # INY / INY
    a.op(0xC0, 4 + 2 * PF.ROWS)          # CPY #32
    a.branch(0xD0, 'tail')
    a.label('even')
    a.abs16(0x4C, ORIG_SHIFT)            # JMP $8B93
    a.label('h16')                       # 16x16 entry: same buffer layout, no header gap
    a.op(0xA5, 0xC5, 0xC9, 0xE0)         # LDA $C5 / CMP #$E0
    a.branch(0x90, 'o16')                # BCC o16
    a.op(0xC9, 0xF0)                     # CMP #$F0
    a.branch(0xF0, 'o16')                # BEQ o16
    a.abs16(0x4C, 'pair')                # JMP pair
    a.label('o16')
    a.op(0xA5, 0xC4, 0x85, 0xF8)         # LDA $C4 / STA $F8
    a.abs16(0x4C, ORIG_16)               # JMP $8B4D
    a.label('base_lo')
    bases = []
    for x in range(0x1A):
        hi = 0xE0 + x
        k = PF.HI.index(hi) if hi in PF.HI else 0
        bases.append(pt + 2 * len(PF.LO) * k)
    a.op(*[v & 0xFF for v in bases])
    a.label('base_hi')
    a.op(*[v >> 8 for v in bases])
    for m in ('m1', 'm2'):
        a.labels[m + '+1'] = a.labels[m] + 1
        a.labels[m + '+2'] = a.labels[m] + 2
    code = a.link()
    assert len(code) <= 528, len(code)

    w = Asm(WRAP_12)
    w.abs16(0x4C, HOOK_ORG)
    w16 = Asm(WRAP_16)
    w16.abs16(0x4C, a.labels['h16'])
    w16.op(0xEA)                         # NOP
    return {
        (HOOK_BANK, HOOK_OFF): code,
        (HOOK_BANK, WRAP_12 - 0x8000): w.link(),
        (HOOK_BANK, WRAP_16 - 0x8000): w16.link(),
        (DATA_BANK, DATA_OFF): planes + table,
    }
