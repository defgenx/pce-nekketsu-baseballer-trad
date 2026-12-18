//! BPS patch application (the format tools/mkbps.py writes and Flips applies).

fn read_num(p: &[u8], i: &mut usize) -> Result<u64, String> {
    let (mut n, mut shift) = (0u64, 1u64);
    loop {
        let x = *p.get(*i).ok_or("patch ends inside a number")? as u64;
        *i += 1;
        n += (x & 0x7F) * shift;
        if x & 0x80 != 0 {
            return Ok(n);
        }
        shift <<= 7;
        n += shift;
    }
}

fn le32(b: &[u8]) -> u32 {
    u32::from_le_bytes([b[0], b[1], b[2], b[3]])
}

pub fn apply(source: &[u8], patch: &[u8]) -> Result<Vec<u8>, String> {
    if patch.len() < 16 || &patch[..4] != b"BPS1" {
        return Err("not a BPS patch".into());
    }
    let end = patch.len() - 12;
    if crc32fast::hash(&patch[..patch.len() - 4]) != le32(&patch[patch.len() - 4..]) {
        return Err("the embedded patch is damaged".into());
    }
    if crc32fast::hash(source) != le32(&patch[end..]) {
        return Err("the disc image is not the one the patch was made for".into());
    }
    let mut i = 4;
    let src_size = read_num(patch, &mut i)? as usize;
    let dst_size = read_num(patch, &mut i)? as usize;
    let meta = read_num(patch, &mut i)? as usize;
    i += meta;
    if src_size != source.len() {
        return Err("source size differs from the patch's".into());
    }
    let mut out = Vec::with_capacity(dst_size);
    let (mut src_rel, mut dst_rel) = (0i64, 0i64);
    while i < end {
        let d = read_num(patch, &mut i)?;
        let len = (d >> 2) as usize + 1;
        match d & 3 {
            0 => {
                let at = out.len();
                out.extend_from_slice(source.get(at..at + len).ok_or("source read past end")?);
            }
            1 => {
                out.extend_from_slice(patch.get(i..i + len).ok_or("target read past end")?);
                i += len;
            }
            2 => {
                let o = read_num(patch, &mut i)? as i64;
                src_rel += if o & 1 != 0 { -(o >> 1) } else { o >> 1 };
                let s = src_rel as usize;
                out.extend_from_slice(source.get(s..s + len).ok_or("source copy past end")?);
                src_rel += len as i64;
            }
            _ => {
                let o = read_num(patch, &mut i)? as i64;
                dst_rel += if o & 1 != 0 { -(o >> 1) } else { o >> 1 };
                for _ in 0..len {
                    let b = *out.get(dst_rel as usize).ok_or("target copy past end")?;
                    out.push(b);
                    dst_rel += 1;
                }
            }
        }
    }
    if out.len() != dst_size || crc32fast::hash(&out) != le32(&patch[end + 4..]) {
        return Err("patched image does not match the expected result".into());
    }
    Ok(out)
}
