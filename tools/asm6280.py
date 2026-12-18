"""Two-pass HuC6280 assembler for the patches this project writes in assembly.

Opcodes come from tools/dis.py, so the assembler and the disassembler share one table.

Source syntax:
  name:            label (a leading '.' makes it local to the last global label)
  NAME = expr      constant
  .org expr        start a section at expr (each section is one patch)
  .db / .dw        bytes / little-endian words; .db also takes "strings"
  .ds n            n zero bytes
  ; comment
Operands: #e  e  e,X  e,Y  (e)  (e,X)  (e),Y  A, and for BBRn/BBSn `zp,label`,
for TII/TIA/... `src,dst,len`, for TST `#imm,addr[,X]`. `<e` / `>e` are the low / high
byte. An operand uses zero-page form only when its value is known on the first pass and
below $100; forward references always assemble as absolute, and `!e` forces absolute
(I/O ports at $0000-$1FFF, which zero page would put at $2000+).
"""
import importlib.util
import os
import re

_spec = importlib.util.spec_from_file_location(
    'huc_dis', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dis.py'))
_dis = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_dis)

OPCODES = {}
for _op, (_n, _m) in _dis.OPS.items():
    if (_n, _m) not in OPCODES:
        OPCODES[(_n, _m)] = _op
SIZE = _dis.SIZE


class AsmError(Exception):
    pass


class Assembler:
    def __init__(self, consts=None):
        self.consts = dict(consts or {})

    # ---- expressions -------------------------------------------------------------
    def _eval(self, text, syms, strict):
        s = text.strip()
        if s.startswith('<'):
            return self._eval(s[1:], syms, strict) & 0xFF
        if s.startswith('>'):
            return (self._eval(s[1:], syms, strict) >> 8) & 0xFF

        def num(m):
            t = m.group(0)
            if t.startswith('$'):
                return str(int(t[1:], 16))
            if t.startswith('%'):
                return str(int(t[1:], 2))
            return t

        def sym(m):
            name = m.group(0)
            if name.startswith('.'):
                name = self.scope + name
            if name in syms:
                return str(syms[name])
            if strict:
                raise AsmError('undefined symbol %s' % name)
            raise KeyError(name)

        expr = re.sub(r'\$[0-9A-Fa-f]+|%[01]+', num, s)
        expr = re.sub(r'(?<![0-9A-Za-z_.])\.?[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?',
                      sym, expr)
        if not re.fullmatch(r'[0-9+\-*/%&|^()<> ~]*', expr):
            raise AsmError('bad expression %r' % text)
        return int(eval(expr.replace('/', '//'), {'__builtins__': {}}))

    def value(self, text, strict):
        try:
            return self._eval(text, self.syms, strict)
        except KeyError:
            return None

    # ---- operand parsing ----------------------------------------------------------
    def operand_mode(self, name, arg):
        """Return (mode, [expr texts]) for mnemonic `name` and operand text `arg`."""
        a = arg.strip()
        if name in ('TII', 'TDD', 'TIN', 'TIA', 'TAI'):
            return 'blk', [x.strip().lstrip('!') for x in a.split(',')]
        if re.fullmatch(r'BB[RS][0-7]', name):
            zp, tgt = a.split(',')
            return 'zpr', [zp.strip(), tgt.strip()]
        if name == 'TST':
            parts = [x.strip() for x in a.split(',')]
            imm, addr = parts[0][1:], parts[1]
            force_abs = addr.startswith('!')
            addr = addr.lstrip('!')
            known = self.value(addr, False)
            x = len(parts) == 3
            if known is not None and known < 0x100 and not force_abs:
                return ('zpximm' if x else 'zpimm'), [imm, addr]
            return ('abximm' if x else 'absimm'), [imm, addr]
        if a == '':
            return ('acc' if (name, 'acc') in OPCODES and (name, 'imp') not in OPCODES
                    else 'imp'), []
        if a.upper() == 'A':
            return 'acc', []
        if a.startswith('#'):
            return 'imm', [a[1:]]
        if name in ('BPL', 'BMI', 'BVC', 'BVS', 'BCC', 'BCS', 'BNE', 'BEQ', 'BRA', 'BSR'):
            return 'rel', [a]
        m = re.fullmatch(r'\((.*),\s*[Xx]\)', a)
        if m:
            if name == 'JMP':
                return 'iax', [m.group(1)]
            return 'inx', [m.group(1)]
        m = re.fullmatch(r'\((.*)\),\s*[Yy]', a)
        if m:
            return 'iny', [m.group(1)]
        m = re.fullmatch(r'\((.*)\)', a)
        if m and name == 'JMP':
            return 'ind', [m.group(1)]
        if m and (name, 'izp') in OPCODES:
            return 'izp', [m.group(1)]
        idx = None
        m = re.fullmatch(r'(.*),\s*([XxYy])', a)
        if m:
            a, idx = m.group(1), m.group(2).upper()
        force_abs = a.startswith('!')
        if force_abs:
            a = a[1:]
        known = self.value(a, False)
        zp = known is not None and known < 0x100 and not force_abs
        if idx is None:
            mode = 'zp' if zp and (name, 'zp') in OPCODES else 'abs'
        elif idx == 'X':
            mode = 'zpx' if zp and (name, 'zpx') in OPCODES else 'abx'
        else:
            mode = 'zpy' if zp and (name, 'zpy') in OPCODES else 'aby'
        return mode, [a]

    # ---- passes -------------------------------------------------------------------
    def assemble(self, source):
        """Return [(org, bytes)] sections and the symbol table."""
        lines = []
        for ln, raw in enumerate(source.splitlines(), 1):
            text = raw.split(';', 1)[0].rstrip()
            if '"' in raw.split(';', 1)[0]:          # a ';' inside a string
                text = raw.rstrip()
                q = text.find('"')
                semi = text.find(';', text.rfind('"'))
                if semi >= 0:
                    text = text[:semi].rstrip()
            lines.append((ln, text))
        self.syms = dict(self.consts)
        self.modes = {}
        self._pass(lines, first=True)
        self._pass(lines, first=False)
        return self.sections, self.syms

    def _pass(self, lines, first):
        self.sections = []
        cur = None
        pc = None
        self.scope = ''
        for ln, text in lines:
            try:
                if not text.strip():
                    continue
                m = re.match(r'^(\.?[A-Za-z_][A-Za-z0-9_]*):(.*)$', text.strip())
                if m:
                    name = m.group(1)
                    if not name.startswith('.'):
                        self.scope = name
                    else:
                        name = self.scope + name
                    if pc is None:
                        raise AsmError('label before .org')
                    if first and name in self.syms:
                        raise AsmError('duplicate label %s' % name)
                    self.syms[name] = pc
                    text = m.group(2)
                    if not text.strip():
                        continue
                m = re.match(r'^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)$', text)
                if m:
                    v = self.value(m.group(2), not first)
                    if v is None and not first:
                        raise AsmError('undefined constant value')
                    if v is not None:
                        self.syms[m.group(1)] = v
                    continue
                parts = text.strip().split(None, 1)
                op = parts[0].upper()
                arg = parts[1] if len(parts) > 1 else ''
                if op == '.ORG':
                    pc = self.value(arg, True)
                    cur = [pc, bytearray()]
                    self.sections.append(cur)
                    continue
                if cur is None:
                    raise AsmError('code before .org')
                if op == '.DB':
                    out = bytearray()
                    for item in _split_args(arg):
                        if item.startswith('"'):
                            out += item[1:-1].encode('latin-1')
                        else:
                            v = self.value(item, not first)
                            out.append((v or 0) & 0xFF)
                    cur[1] += out
                    pc += len(out)
                    continue
                if op == '.DW':
                    for item in _split_args(arg):
                        v = self.value(item, not first) or 0
                        cur[1] += bytes([v & 0xFF, (v >> 8) & 0xFF])
                        pc += 2
                    continue
                if op == '.DS':
                    n = self.value(arg, True)
                    cur[1] += bytes(n)
                    pc += n
                    continue
                key = (ln, op)
                if first:
                    mode, exprs = self.operand_mode(op, arg)
                    self.modes[key] = (mode, exprs)
                else:
                    mode, exprs = self.modes[key]
                if (op, mode) not in OPCODES:
                    raise AsmError('no %s %s' % (op, mode))
                code = OPCODES[(op, mode)]
                size = SIZE[mode]
                b = bytearray([code])
                if not first:
                    vals = [self.value(e, True) for e in exprs]
                    b += _encode(mode, vals, pc)
                else:
                    b += bytes(size - 1)
                assert len(b) == size, (op, mode)
                cur[1] += b
                pc += size
            except AsmError as e:
                raise AsmError('line %d: %s: %s' % (ln, text.strip(), e))


def _split_args(arg):
    out, cur, q = [], '', False
    for ch in arg:
        if ch == '"':
            q = not q
        if ch == ',' and not q:
            out.append(cur.strip())
            cur = ''
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def _rel(target, pc_after):
    d = target - pc_after
    if not -128 <= d < 128:
        raise AsmError('branch out of range (%d)' % d)
    return d & 0xFF


def _encode(mode, v, pc):
    w = lambda x: bytes([x & 0xFF, (x >> 8) & 0xFF])
    if mode in ('imp', 'acc'):
        return b''
    if mode in ('imm', 'zp', 'zpx', 'zpy', 'inx', 'iny', 'izp'):
        if not 0 <= v[0] < 0x100 and not (mode == 'imm' and -128 <= v[0] < 0):
            raise AsmError('byte operand out of range: %d' % v[0])
        return bytes([v[0] & 0xFF])
    if mode == 'rel':
        return bytes([_rel(v[0], pc + 2)])
    if mode in ('abs', 'abx', 'aby', 'ind', 'iax'):
        return w(v[0])
    if mode == 'zpr':
        return bytes([v[0] & 0xFF, _rel(v[1], pc + 3)])
    if mode in ('zpimm', 'zpximm'):
        return bytes([v[0] & 0xFF, v[1] & 0xFF])
    if mode in ('absimm', 'abximm'):
        return bytes([v[0] & 0xFF]) + w(v[1])
    if mode == 'blk':
        return w(v[0]) + w(v[1]) + w(v[2])
    raise AsmError('mode %s' % mode)


def assemble(source, consts=None):
    return Assembler(consts).assemble(source)
