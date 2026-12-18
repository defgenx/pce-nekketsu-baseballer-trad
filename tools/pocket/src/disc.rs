//! Reads a CD image into the single raw image `chdman extractcd` writes (2352-byte
//! frames, audio little-endian, stored pregaps included), and writes it back as one
//! bin per track with a cue sheet (`chdman extractcd --splitbin` layout).

use std::fs::{self, File};
use std::io::{BufReader, Write};
use std::path::Path;

use chd::metadata::{KnownMetadata, Metadata, MetadataTag};
use chd::Chd;

const FRAME: usize = 2352;
const CHD_FRAME: usize = 2448; // frame plus subcode
const CHD_TRACK_PADDING: u64 = 4; // tracks start on a multiple of 4 frames in a CHD

pub struct Track {
    pub number: u32,
    pub kind: String,
    /// First frame of the track in the image (its INDEX 00 when the pregap is stored).
    pub start: u64,
    /// Pregap frames held in the image before INDEX 01.
    pub pregap: u64,
    /// Pregap frames not held in the image (a cue PREGAP command).
    pub virtual_pregap: u64,
}

pub struct Image {
    pub data: Vec<u8>,
    pub tracks: Vec<Track>,
}

pub fn read(path: &Path) -> Result<Image, String> {
    let ext = path.extension().and_then(|x| x.to_str()).map(str::to_ascii_lowercase);
    match ext.as_deref() {
        Some("chd") => read_chd(path),
        Some("cue") => read_cue(path),
        _ => Err(format!("{}: give a .chd or a .cue file", path.display())),
    }
}

fn field<'a>(text: &'a str, key: &str) -> Option<&'a str> {
    text.split_whitespace().find_map(|w| w.strip_prefix(key)?.strip_prefix(':'))
}

fn read_chd(path: &Path) -> Result<Image, String> {
    let f = File::open(path).map_err(|e| format!("{}: {e}", path.display()))?;
    let mut chd = Chd::open(BufReader::new(f), None).map_err(|e| format!("CHD: {e}"))?;
    let metas: Vec<Metadata> = chd
        .metadata_refs()
        .try_into()
        .map_err(|e| format!("CHD metadata: {e:?}"))?;

    struct Meta {
        number: u32,
        kind: String,
        frames: u64,
        pregap: u64,
        stored_pregap: bool,
    }
    let mut metas_cd: Vec<Meta> = Vec::new();
    for m in metas {
        if m.metatag() != KnownMetadata::CdRomTrack2 as u32 && m.metatag() != KnownMetadata::CdRomTrack as u32 {
            continue;
        }
        let text = String::from_utf8_lossy(&m.value).trim_end_matches('\0').to_string();
        let num = |k| field(&text, k).and_then(|v| v.parse::<u64>().ok());
        metas_cd.push(Meta {
            number: num("TRACK").ok_or("CHD track without number")? as u32,
            kind: field(&text, "TYPE").ok_or("CHD track without type")?.to_string(),
            frames: num("FRAMES").ok_or("CHD track without frame count")?,
            pregap: num("PREGAP").unwrap_or(0),
            stored_pregap: field(&text, "PGTYPE").is_some_and(|t| t.starts_with('V')),
        });
    }
    if metas_cd.is_empty() {
        return Err("this CHD holds no CD tracks".into());
    }
    metas_cd.sort_by_key(|m| m.number);
    for m in &metas_cd {
        if m.kind != "AUDIO" && m.kind != "MODE1_RAW" && m.kind != "MODE2_RAW" {
            return Err(format!("track {} has type {}, expected raw 2352-byte frames", m.number, m.kind));
        }
    }

    // Where each track's frames sit among the CHD's (padded) frames.
    let mut spans = Vec::new();
    let mut chd_pos = 0u64;
    for m in &metas_cd {
        spans.push((chd_pos, m.frames, m.kind == "AUDIO"));
        chd_pos += m.frames.div_ceil(CHD_TRACK_PADDING) * CHD_TRACK_PADDING;
    }
    let total: u64 = metas_cd.iter().map(|m| m.frames).sum();
    let mut data = Vec::with_capacity(total as usize * FRAME);

    let hunk_bytes = chd.header().hunk_size() as usize;
    let per_hunk = (hunk_bytes / CHD_FRAME) as u64;
    let hunks = chd.header().hunk_count();
    let mut hunk_buf = chd.get_hunksized_buffer();
    let mut cmp = Vec::new();
    let mut span = 0usize;
    'outer: for h in 0..hunks {
        chd.hunk(h)
            .and_then(|mut hk| hk.read_hunk_in(&mut cmp, &mut hunk_buf))
            .map_err(|e| format!("CHD hunk {h}: {e}"))?;
        for k in 0..per_hunk {
            let frame = h as u64 * per_hunk + k;
            while span < spans.len() && frame >= spans[span].0 + spans[span].1 {
                span += 1;
            }
            if span == spans.len() {
                break 'outer;
            }
            let (first, _, audio) = spans[span];
            if frame < first {
                continue; // padding between tracks
            }
            let at = (k as usize) * CHD_FRAME;
            let sector = &hunk_buf[at..at + FRAME];
            if audio {
                // CHD keeps CD audio big-endian; bin files are little-endian.
                for pair in sector.chunks_exact(2) {
                    data.push(pair[1]);
                    data.push(pair[0]);
                }
            } else {
                data.extend_from_slice(sector);
            }
        }
    }
    if data.len() != total as usize * FRAME {
        return Err("CHD ended before its last track".into());
    }

    let mut tracks = Vec::new();
    let mut pos = 0u64;
    for m in &metas_cd {
        let (pregap, virtual_pregap) = if m.stored_pregap { (m.pregap, 0) } else { (0, m.pregap) };
        tracks.push(Track {
            number: m.number,
            kind: if m.kind == "AUDIO" { "AUDIO".into() } else { m.kind.replace("_RAW", "/2352") },
            start: pos,
            pregap,
            virtual_pregap,
        });
        pos += m.frames;
    }
    Ok(Image { data, tracks })
}

fn msf(text: &str) -> Result<u64, String> {
    let p: Vec<u64> = text.split(':').map(|x| x.parse().map_err(|_| format!("bad time {text}"))).collect::<Result<_, _>>()?;
    if p.len() != 3 {
        return Err(format!("bad time {text}"));
    }
    Ok((p[0] * 60 + p[1]) * 75 + p[2])
}

fn read_cue(path: &Path) -> Result<Image, String> {
    let dir = path.parent().unwrap_or(Path::new("."));
    let text = fs::read_to_string(path).map_err(|e| format!("{}: {e}", path.display()))?;
    let mut data = Vec::new();
    let mut file_start = 0u64;
    struct Pending {
        number: u32,
        kind: String,
        idx0: Option<u64>,
        idx1: Option<u64>,
        pregap_cmd: u64,
    }
    let mut pend: Vec<Pending> = Vec::new();
    for line in text.lines() {
        let l = line.trim();
        if let Some(rest) = l.strip_prefix("FILE ") {
            let name = rest
                .split('"')
                .nth(1)
                .map(str::to_string)
                .unwrap_or_else(|| rest.rsplit_once(' ').map(|x| x.0).unwrap_or(rest).to_string());
            file_start = (data.len() / FRAME) as u64;
            let bin = fs::read(dir.join(&name)).map_err(|e| format!("{name}: {e}"))?;
            if bin.len() % FRAME != 0 {
                return Err(format!("{name}: size is not a whole number of 2352-byte frames"));
            }
            data.extend_from_slice(&bin);
        } else if let Some(rest) = l.strip_prefix("TRACK ") {
            let mut it = rest.split_whitespace();
            let number = it.next().and_then(|n| n.parse().ok()).ok_or("bad TRACK line")?;
            let kind = it.next().ok_or("bad TRACK line")?.to_string();
            pend.push(Pending { number, kind, idx0: None, idx1: None, pregap_cmd: 0 });
        } else if let Some(rest) = l.strip_prefix("INDEX ") {
            let mut it = rest.split_whitespace();
            let n: u32 = it.next().and_then(|n| n.parse().ok()).ok_or("bad INDEX line")?;
            let t = file_start + msf(it.next().ok_or("bad INDEX line")?)?;
            let cur = pend.last_mut().ok_or("INDEX before TRACK")?;
            match n {
                0 => cur.idx0 = Some(t),
                1 => cur.idx1 = Some(t),
                _ => {}
            }
        } else if let Some(rest) = l.strip_prefix("PREGAP ") {
            pend.last_mut().ok_or("PREGAP before TRACK")?.pregap_cmd = msf(rest.trim())?;
        }
    }
    let mut tracks = Vec::new();
    for p in pend {
        let i1 = p.idx1.ok_or(format!("track {} has no INDEX 01", p.number))?;
        let start = p.idx0.unwrap_or(i1);
        tracks.push(Track { number: p.number, kind: p.kind, start, pregap: i1 - start, virtual_pregap: p.pregap_cmd });
    }
    if tracks.is_empty() {
        return Err("the cue sheet lists no tracks".into());
    }
    Ok(Image { data, tracks })
}

fn time(frames: u64) -> String {
    format!("{:02}:{:02}:{:02}", frames / 75 / 60, frames / 75 % 60, frames % 75)
}

/// Write `name (Track NN).bin` files and `name.cue` into `dir`.
pub fn write_split(dir: &Path, name: &str, data: &[u8], tracks: &[Track]) -> Result<(), String> {
    fs::create_dir_all(dir).map_err(|e| format!("{}: {e}", dir.display()))?;
    let total = (data.len() / FRAME) as u64;
    let mut cue = String::new();
    for (i, t) in tracks.iter().enumerate() {
        let end = tracks.get(i + 1).map_or(total, |n| n.start);
        let file = format!("{name} (Track {:02}).bin", t.number);
        fs::write(dir.join(&file), &data[t.start as usize * FRAME..end as usize * FRAME])
            .map_err(|e| format!("{file}: {e}"))?;
        cue += &format!("FILE \"{file}\" BINARY\n  TRACK {:02} {}\n", t.number, t.kind);
        if t.virtual_pregap > 0 {
            cue += &format!("    PREGAP {}\n", time(t.virtual_pregap));
        }
        if t.pregap > 0 {
            cue += &format!("    INDEX 00 00:00:00\n    INDEX 01 {}\n", time(t.pregap));
        } else {
            cue += "    INDEX 01 00:00:00\n";
        }
    }
    let mut f = File::create(dir.join(format!("{name}.cue"))).map_err(|e| e.to_string())?;
    f.write_all(cue.as_bytes()).map_err(|e| e.to_string())
}
