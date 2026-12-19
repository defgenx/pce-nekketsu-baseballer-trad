//! Writes a CD image as an uncompressed CHD v5 (chdman, MAME and libchdr read it).
//! Layout: header, track metadata, hunk map, then hunks aligned to the hunk size.

use std::fs::File;
use std::io::{BufWriter, Seek, SeekFrom, Write};
use std::path::Path;

use sha1::{Digest, Sha1};

use crate::disc::Track;

const FRAME: usize = 2352;
const UNIT: usize = 2448; // frame plus 96 bytes of subcode
const HUNK: usize = UNIT * 8;
const HEADER: usize = 124;
const PADDING: u64 = 4; // each track starts on a multiple of 4 frames
const CHT2: u32 = u32::from_be_bytes(*b"CHT2");
const CHECKSUM: u8 = 0x01;

fn metadata(tracks: &[Track], total: u64) -> Vec<String> {
    tracks
        .iter()
        .enumerate()
        .map(|(i, t)| {
            let end = tracks.get(i + 1).map_or(total, |n| n.start);
            // CHD names for the cue types of a 2352-byte image.
            let kind = match t.kind.as_str() {
                "MODE1/2352" => "MODE1_RAW",
                "MODE2/2352" => "MODE2_RAW",
                k => k,
            };
            // Same strings as chdman: a stored pregap is "V" + type, none is MODE1.
            let (pregap, pgtype) = if t.pregap > 0 {
                (t.pregap, format!("V{kind}"))
            } else if t.virtual_pregap > 0 {
                (t.virtual_pregap, kind.to_string())
            } else {
                (0, "MODE1".to_string())
            };
            format!(
                "TRACK:{} TYPE:{} SUBTYPE:NONE FRAMES:{} PREGAP:{} PGTYPE:{} PGSUB:NONE POSTGAP:0",
                t.number,
                kind,
                end - t.start,
                pregap,
                pgtype
            )
        })
        .collect()
}

/// `data` is the `chdman extractcd` image (audio little-endian); `tracks` its layout.
pub fn write(path: &Path, data: &[u8], tracks: &[Track]) -> Result<(), String> {
    let err = |e: std::io::Error| format!("{}: {e}", path.display());
    let total = (data.len() / FRAME) as u64;
    let meta: Vec<Vec<u8>> = metadata(tracks, total)
        .into_iter()
        .map(|s| {
            let mut b = s.into_bytes();
            b.push(0);
            b
        })
        .collect();

    let units: u64 = tracks
        .iter()
        .enumerate()
        .map(|(i, t)| (tracks.get(i + 1).map_or(total, |n| n.start) - t.start).div_ceil(PADDING) * PADDING)
        .sum();
    let logical = units * UNIT as u64;
    let hunks = logical.div_ceil(HUNK as u64);

    let meta_len: usize = meta.iter().map(|m| 16 + m.len()).sum();
    let map_at = HEADER + meta_len;
    let first_hunk = (map_at + hunks as usize * 4).div_ceil(HUNK);

    let mut f = BufWriter::new(File::create(path).map_err(err)?);
    f.write_all(&[0; HEADER]).map_err(err)?;
    let mut at = HEADER as u64;
    for (i, m) in meta.iter().enumerate() {
        let next = if i + 1 < meta.len() { at + 16 + m.len() as u64 } else { 0 };
        f.write_all(&CHT2.to_be_bytes()).map_err(err)?;
        f.write_all(&[CHECKSUM]).map_err(err)?;
        f.write_all(&(m.len() as u32).to_be_bytes()[1..]).map_err(err)?;
        f.write_all(&next.to_be_bytes()).map_err(err)?;
        f.write_all(m).map_err(err)?;
        at += 16 + m.len() as u64;
    }
    for h in 0..hunks {
        f.write_all(&(first_hunk as u32 + h as u32).to_be_bytes()).map_err(err)?;
    }
    f.write_all(&vec![0; first_hunk * HUNK - (map_at + hunks as usize * 4)]).map_err(err)?;

    // Hunk data: per track its frames (audio byte-swapped, zero subcode), then padding frames.
    let mut raw = Sha1::new();
    let mut written = 0u64;
    let mut unit = [0u8; UNIT];
    for (i, t) in tracks.iter().enumerate() {
        let end = tracks.get(i + 1).map_or(total, |n| n.start);
        let audio = t.kind == "AUDIO";
        let frames = end - t.start;
        for n in 0..frames.div_ceil(PADDING) * PADDING {
            unit.fill(0);
            if n < frames {
                let at = (t.start + n) as usize * FRAME;
                unit[..FRAME].copy_from_slice(&data[at..at + FRAME]);
                if audio {
                    for pair in unit[..FRAME].chunks_exact_mut(2) {
                        pair.swap(0, 1);
                    }
                }
            }
            raw.update(unit);
            f.write_all(&unit).map_err(err)?;
            written += UNIT as u64;
        }
    }
    f.write_all(&vec![0; (hunks * HUNK as u64 - written) as usize]).map_err(err)?;
    let raw: [u8; 20] = raw.finalize().into();

    // Overall SHA1: the raw SHA1, then the sorted (tag, SHA1) pairs of checksummed metadata.
    let mut pairs: Vec<[u8; 24]> = meta
        .iter()
        .map(|m| {
            let mut p = [0u8; 24];
            p[..4].copy_from_slice(&CHT2.to_be_bytes());
            p[4..].copy_from_slice(&Sha1::digest(m));
            p
        })
        .collect();
    pairs.sort();
    let mut overall = Sha1::new();
    overall.update(raw);
    for p in &pairs {
        overall.update(p);
    }
    let overall: [u8; 20] = overall.finalize().into();

    let mut h = Vec::with_capacity(HEADER);
    h.extend_from_slice(b"MComprHD");
    h.extend_from_slice(&(HEADER as u32).to_be_bytes());
    h.extend_from_slice(&5u32.to_be_bytes());
    h.extend_from_slice(&[0; 16]); // no compressors
    h.extend_from_slice(&logical.to_be_bytes());
    h.extend_from_slice(&(map_at as u64).to_be_bytes());
    h.extend_from_slice(&(HEADER as u64).to_be_bytes());
    h.extend_from_slice(&(HUNK as u32).to_be_bytes());
    h.extend_from_slice(&(UNIT as u32).to_be_bytes());
    h.extend_from_slice(&raw);
    h.extend_from_slice(&overall);
    h.extend_from_slice(&[0; 20]); // no parent
    f.seek(SeekFrom::Start(0)).map_err(err)?;
    f.write_all(&h).map_err(err)?;
    f.flush().map_err(err)
}

#[cfg(test)]
mod tests {
    /// NEKKETSU_JP_CHD=path cargo test -- --ignored: rewriting the Japanese disc must give
    /// back its SHA1s (chdman stores the same ones whatever the compression).
    #[test]
    #[ignore]
    fn same_sha1_as_the_japanese_chd() {
        let src = std::path::PathBuf::from(std::env::var("NEKKETSU_JP_CHD").unwrap());
        let image = crate::disc::read(&src).unwrap();
        let out = std::env::temp_dir().join("nekketsu-roundtrip.chd");
        super::write(&out, &image.data, &image.tracks).unwrap();
        let h = std::fs::read(&out).unwrap();
        std::fs::remove_file(&out).ok();
        let hex = |b: &[u8]| b.iter().map(|x| format!("{x:02x}")).collect::<String>();
        assert_eq!(hex(&h[64..84]), "390d3fabcc9b8869fd27f558f5e21e8e3f78db8a");
        assert_eq!(hex(&h[84..104]), "cc0a184c2ee5a1c5e3aea7114fbd82a56376e000");
    }
}
