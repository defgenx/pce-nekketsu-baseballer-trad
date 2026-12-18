"""Write 2048-byte data sectors into the Mode 1/2352 data track of work/game.bin.

Track 2 (the data track) starts at LBA TRACK2_LBA (cue INDEX 01 00:47:65); track2.iso
sector n is raw sector TRACK2_LBA + n. EDC and ECC (P/Q) are recomputed per sector.
"""
SECTOR_RAW = 2352
TRACK2_LBA = (47 * 75) + 65

_F = [0] * 256
_B = [0] * 256
_EDC = [0] * 256
for _i in range(256):
    _j = ((_i << 1) ^ (0x11D if _i & 0x80 else 0)) & 0xFF
    _F[_i] = _j
    _B[_i ^ _j] = _i
    _e = _i
    for _ in range(8):
        _e = (_e >> 1) ^ (0xD8018001 if _e & 1 else 0)
    _EDC[_i] = _e


def edc(data):
    e = 0
    for x in data:
        e = (e >> 8) ^ _EDC[(e ^ x) & 0xFF]
    return e


def _ecc_block(src, major_count, minor_count, major_mult, minor_inc):
    size = major_count * minor_count
    out = bytearray(2 * major_count)
    for major in range(major_count):
        index = (major >> 1) * major_mult + (major & 1)
        a = b = 0
        for _ in range(minor_count):
            t = src[index]
            index += minor_inc
            if index >= size:
                index -= size
            a ^= t
            b ^= t
            a = _F[a]
        a = _B[_F[a] ^ b]
        out[major] = a
        out[major + major_count] = a ^ b
    return out


def finish(raw):
    """Fill EDC and ECC of a Mode 1 raw sector (bytearray of 2352) in place."""
    raw[0x810:0x814] = edc(raw[0:0x810]).to_bytes(4, 'little')
    raw[0x814:0x81C] = bytes(8)
    raw[0x81C:0x8C8] = _ecc_block(raw[0xC:0x81C], 86, 24, 2, 86)
    raw[0x8C8:0x930] = _ecc_block(raw[0xC:0x8C8], 52, 43, 86, 88)
    return raw


def patch_bin(binf, sectors):
    """binf: open 'r+b' file of the whole disc; sectors: {iso sector: 2048 bytes}."""
    for n, data in sorted(sectors.items()):
        assert len(data) == 2048
        off = (TRACK2_LBA + n) * SECTOR_RAW
        binf.seek(off)
        raw = bytearray(binf.read(SECTOR_RAW))
        raw[16:16 + 2048] = data
        binf.seek(off)
        binf.write(finish(raw))
