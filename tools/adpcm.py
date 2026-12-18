"""Decode PC Engine CD ADPCM (MSM5205, high nibble first) from track-2 sectors to WAV."""
import struct, sys, wave

STEPS = [16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97,
         107, 118, 130, 143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449,
         494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552]
ADJ = [-1, -1, -1, -1, 2, 4, 6, 8]


def decode(data):
    sig, idx, out = 0, 0, []
    for b in data:
        for nib in (b >> 4, b & 15):
            step = STEPS[idx]
            d = step >> 3
            if nib & 1: d += step >> 2
            if nib & 2: d += step >> 1
            if nib & 4: d += step
            sig = max(-2048, min(2047, sig - d if nib & 8 else sig + d))
            idx = max(0, min(48, idx + ADJ[nib & 7]))
            out.append(sig << 4)
    return out


def write(path, samples, rate):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(struct.pack('<%dh' % len(samples), *samples))


if __name__ == '__main__':
    iso, sector, count, rate_code, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4], 0), sys.argv[5]
    with open(iso, 'rb') as f:
        f.seek(sector * 2048); data = f.read(count * 2048)
    write(out, decode(data), 32000 // (16 - rate_code))
