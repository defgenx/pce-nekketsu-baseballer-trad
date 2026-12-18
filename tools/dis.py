#!/usr/bin/env python3
"""Minimal HuC6280 disassembler. Usage: dis.py FILE OFFSET LENGTH [BASEADDR]"""
import sys

# mode: imp, imm, zp, zpx, zpy, abs, abx, aby, ind, inx, iny, izp, rel, acc, iax, zpr(bbr/bbs), blk, tii etc.
OPS = {}
def add(op, name, mode): OPS[op] = (name, mode)

base = {
 'ORA': (0x01, 0x05, 0x09, 0x0D, 0x11, 0x15, 0x19, 0x1D, 0x12),
 'AND': (0x21, 0x25, 0x29, 0x2D, 0x31, 0x35, 0x39, 0x3D, 0x32),
 'EOR': (0x41, 0x45, 0x49, 0x4D, 0x51, 0x55, 0x59, 0x5D, 0x52),
 'ADC': (0x61, 0x65, 0x69, 0x6D, 0x71, 0x75, 0x79, 0x7D, 0x72),
 'STA': (0x81, 0x85, None, 0x8D, 0x91, 0x95, 0x99, 0x9D, 0x92),
 'LDA': (0xA1, 0xA5, 0xA9, 0xAD, 0xB1, 0xB5, 0xB9, 0xBD, 0xB2),
 'CMP': (0xC1, 0xC5, 0xC9, 0xCD, 0xD1, 0xD5, 0xD9, 0xDD, 0xD2),
 'SBC': (0xE1, 0xE5, 0xE9, 0xED, 0xF1, 0xF5, 0xF9, 0xFD, 0xF2),
}
for n, (inx, zp, imm, ab, iny, zpx, aby, abx, izp) in base.items():
    add(inx, n, 'inx'); add(zp, n, 'zp'); add(ab, n, 'abs'); add(iny, n, 'iny')
    add(zpx, n, 'zpx'); add(aby, n, 'aby'); add(abx, n, 'abx'); add(izp, n, 'izp')
    if imm is not None: add(imm, n, 'imm')

for op, n in [(0x10,'BPL'),(0x30,'BMI'),(0x50,'BVC'),(0x70,'BVS'),(0x90,'BCC'),(0xB0,'BCS'),
              (0xD0,'BNE'),(0xF0,'BEQ'),(0x80,'BRA'),(0x44,'BSR')]: add(op, n, 'rel')
for op, n in [(0x00,'BRK'),(0x18,'CLC'),(0x38,'SEC'),(0x58,'CLI'),(0x78,'SEI'),(0xB8,'CLV'),
              (0xD8,'CLD'),(0xF8,'SED'),(0xCA,'DEX'),(0x88,'DEY'),(0xE8,'INX'),(0xC8,'INY'),
              (0xAA,'TAX'),(0xA8,'TAY'),(0x8A,'TXA'),(0x98,'TYA'),(0x9A,'TXS'),(0xBA,'TSX'),
              (0x48,'PHA'),(0x68,'PLA'),(0x08,'PHP'),(0x28,'PLP'),(0xDA,'PHX'),(0xFA,'PLX'),
              (0x5A,'PHY'),(0x7A,'PLY'),(0x40,'RTI'),(0x60,'RTS'),(0xEA,'NOP'),
              (0x02,'SXY'),(0x22,'SAX'),(0x42,'SAY'),(0x62,'CLA'),(0x82,'CLX'),(0xC2,'CLY'),
              (0x54,'CSL'),(0xD4,'CSH'),(0xF4,'SET'),(0x03,'ST0'),(0x13,'ST1'),(0x23,'ST2')]:
    add(op, n, 'imp')
add(0x03,'ST0','imm'); add(0x13,'ST1','imm'); add(0x23,'ST2','imm')
for op, n in [(0x0A,'ASL'),(0x4A,'LSR'),(0x2A,'ROL'),(0x6A,'ROR'),(0x1A,'INC'),(0x3A,'DEC')]: add(op,n,'acc')
for n,(zp,zpx,ab,abx) in {'ASL':(0x06,0x16,0x0E,0x1E),'LSR':(0x46,0x56,0x4E,0x5E),
                          'ROL':(0x26,0x36,0x2E,0x3E),'ROR':(0x66,0x76,0x6E,0x7E),
                          'INC':(0xE6,0xF6,0xEE,0xFE),'DEC':(0xC6,0xD6,0xCE,0xDE)}.items():
    add(zp,n,'zp'); add(zpx,n,'zpx'); add(ab,n,'abs'); add(abx,n,'abx')
add(0xA2,'LDX','imm'); add(0xA6,'LDX','zp'); add(0xB6,'LDX','zpy'); add(0xAE,'LDX','abs'); add(0xBE,'LDX','aby')
add(0xA0,'LDY','imm'); add(0xA4,'LDY','zp'); add(0xB4,'LDY','zpx'); add(0xAC,'LDY','abs'); add(0xBC,'LDY','abx')
add(0x86,'STX','zp'); add(0x96,'STX','zpy'); add(0x8E,'STX','abs')
add(0x84,'STY','zp'); add(0x94,'STY','zpx'); add(0x8C,'STY','abs')
add(0x64,'STZ','zp'); add(0x74,'STZ','zpx'); add(0x9C,'STZ','abs'); add(0x9E,'STZ','abx')
add(0xE0,'CPX','imm'); add(0xE4,'CPX','zp'); add(0xEC,'CPX','abs')
add(0xC0,'CPY','imm'); add(0xC4,'CPY','zp'); add(0xCC,'CPY','abs')
add(0x24,'BIT','zp'); add(0x2C,'BIT','abs'); add(0x89,'BIT','imm'); add(0x34,'BIT','zpx'); add(0x3C,'BIT','abx')
add(0x4C,'JMP','abs'); add(0x6C,'JMP','ind'); add(0x7C,'JMP','iax'); add(0x20,'JSR','abs')
add(0x14,'TRB','zp'); add(0x1C,'TRB','abs'); add(0x04,'TSB','zp'); add(0x0C,'TSB','abs')
add(0x43,'TMA','imm'); add(0x53,'TAM','imm')
add(0x83,'TST','zpimm'); add(0xA3,'TST','zpximm'); add(0x93,'TST','absimm'); add(0xB3,'TST','abximm')
for i in range(8):
    add(0x0F+0x10*i,'BBR%d'%i,'zpr'); add(0x8F+0x10*i,'BBS%d'%i,'zpr')
    add(0x07+0x10*i,'RMB%d'%i,'zp'); add(0x87+0x10*i,'SMB%d'%i,'zp')
for op,n in [(0x73,'TII'),(0xC3,'TDD'),(0xD3,'TIN'),(0xE3,'TIA'),(0xF3,'TAI')]: add(op,n,'blk')

SIZE = {'imp':1,'acc':1,'imm':2,'zp':2,'zpx':2,'zpy':2,'inx':2,'iny':2,'izp':2,'rel':2,
        'abs':3,'abx':3,'aby':3,'ind':3,'iax':3,'zpr':3,'zpimm':3,'zpximm':3,'absimm':4,'abximm':4,'blk':7}

def fmt(mode, b, pc):
    w = lambda i: b[i] | (b[i+1] << 8)
    if mode in ('imp',): return ''
    if mode == 'acc': return 'A'
    if mode == 'imm': return '#$%02X' % b[1]
    if mode == 'zp': return '$%02X' % b[1]
    if mode == 'zpx': return '$%02X,X' % b[1]
    if mode == 'zpy': return '$%02X,Y' % b[1]
    if mode == 'inx': return '($%02X,X)' % b[1]
    if mode == 'iny': return '($%02X),Y' % b[1]
    if mode == 'izp': return '($%02X)' % b[1]
    if mode == 'rel':
        o = b[1] - 256 if b[1] > 127 else b[1]; return '$%04X' % ((pc + 2 + o) & 0xFFFF)
    if mode == 'abs': return '$%04X' % w(1)
    if mode == 'abx': return '$%04X,X' % w(1)
    if mode == 'aby': return '$%04X,Y' % w(1)
    if mode == 'ind': return '($%04X)' % w(1)
    if mode == 'iax': return '($%04X,X)' % w(1)
    if mode == 'zpr':
        o = b[2] - 256 if b[2] > 127 else b[2]; return '$%02X,$%04X' % (b[1], (pc + 3 + o) & 0xFFFF)
    if mode == 'zpimm': return '#$%02X,$%02X' % (b[1], b[2])
    if mode == 'zpximm': return '#$%02X,$%02X,X' % (b[1], b[2])
    if mode == 'absimm': return '#$%02X,$%04X' % (b[1], w(2))
    if mode == 'abximm': return '#$%02X,$%04X,X' % (b[1], w(2))
    if mode == 'blk': return '$%04X,$%04X,$%04X' % (w(1), w(3), w(5))
    return '?'

def main():
    path, off, ln = sys.argv[1], int(sys.argv[2], 0), int(sys.argv[3], 0)
    pc0 = int(sys.argv[4], 0) if len(sys.argv) > 4 else 0
    data = open(path, 'rb').read()[off:off + ln]
    i = 0
    while i < len(data):
        op = data[i]
        if op not in OPS:
            print('%04X  %02X        .db $%02X' % (pc0 + i, op, op)); i += 1; continue
        n, m = OPS[op]; sz = SIZE[m]
        b = data[i:i + sz] + bytes(sz - len(data[i:i + sz]))
        print('%04X  %-12s %s %s' % (pc0 + i, b.hex(' '), n, fmt(m, b, pc0 + i)))
        i += sz

if __name__ == '__main__':
    main()
