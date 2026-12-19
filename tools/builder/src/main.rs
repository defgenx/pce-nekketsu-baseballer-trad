//! Builds the English and French Nekketsu Legend Baseballer from the Japanese disc (CHD,
//! or a cue sheet with its bin files): a CHD for emulators and Analogue Pocket folders.
//! The image layout and the patches are described in patches/README.md.

mod bps;
mod chd_write;
mod disc;

use std::env;
use std::fs;
use std::io::{self, BufRead, IsTerminal, Write};
use std::path::{Path, PathBuf};
use std::process::ExitCode;

const PATCH_EN: &[u8] = include_bytes!("../../../patches/nekketsu_legend_baseballer_en.bps");
const PATCH_FR: &[u8] = include_bytes!("../../../patches/nekketsu_legend_baseballer_fr.bps");

/// The single image `chdman extractcd` writes from the Japanese CHD.
const SOURCE_SIZE: usize = 351_934_464;
const SOURCE_CRC: u32 = 0x820B_10F0;

struct Options {
    input: Option<PathBuf>,
    out: PathBuf,
    langs: Vec<&'static str>,
    chd: bool,
    pocket: bool,
}

fn usage() -> &'static str {
    "usage: nekketsu-build [DISC] [--lang en|fr|both] [--format chd|pocket|both] [--out DIR]\n\
     \n\
     DISC is the Japanese disc: a .chd, or a .cue with its .bin files. Without it, the\n\
     program looks for one next to itself and in the current folder.\n\
     chd:    DIR/Nekketsu Legend - Baseballer (English).chd, for MAME, MiSTer, RetroArch...\n\
     pocket: DIR/Assets/pcecd/common/<name>/, a cue with one bin per track; copy that\n\
             Assets folder to the root of the Pocket's SD card (other emulators open the cue).\n\
     DIR defaults to the folder holding the disc; --lang defaults to both. Without\n\
     --format the program asks (and writes both when nobody can answer)."
}

fn parse_args() -> Result<Options, String> {
    let mut input = None;
    let mut out = None;
    let mut langs = vec!["en", "fr"];
    let mut format = None;
    let mut args = env::args().skip(1);
    while let Some(a) = args.next() {
        match a.as_str() {
            "-h" | "--help" => return Err(usage().to_string()),
            "--lang" => {
                langs = match args.next().as_deref() {
                    Some("en") => vec!["en"],
                    Some("fr") => vec!["fr"],
                    Some("both") => vec!["en", "fr"],
                    _ => return Err("--lang takes en, fr or both".into()),
                }
            }
            "--format" => {
                format = Some(match args.next().as_deref() {
                    Some("chd") => (true, false),
                    Some("pocket") => (false, true),
                    Some("both") => (true, true),
                    _ => return Err("--format takes chd, pocket or both".into()),
                })
            }
            "--out" => out = Some(PathBuf::from(args.next().ok_or("--out takes a folder")?)),
            _ if a.starts_with('-') => return Err(format!("unknown option {a}\n\n{}", usage())),
            _ => input = Some(PathBuf::from(a)),
        }
    }
    let out = out.unwrap_or_default();
    let (chd, pocket) = match format {
        Some(f) => f,
        None if io::stdin().is_terminal() => ask_format()?,
        None => (true, true),
    };
    Ok(Options { input, out, langs, chd, pocket })
}

/// Without --format, the person running it chooses.
fn ask_format() -> Result<(bool, bool), String> {
    println!("What should be written?");
    println!("  1. A CHD file (MAME, MiSTer, RetroArch...)");
    println!("  2. Analogue Pocket folders (a cue with one bin per track)");
    println!("  3. Both");
    print!("Choice [1-3]: ");
    io::stdout().flush().ok();
    let mut line = String::new();
    io::stdin().lock().read_line(&mut line).map_err(|e| e.to_string())?;
    match line.trim() {
        "1" => Ok((true, false)),
        "2" => Ok((false, true)),
        "3" => Ok((true, true)),
        _ => Err("answer 1, 2 or 3".into()),
    }
}

/// Disc images in the program's folder and the current folder.
fn find_discs() -> Vec<PathBuf> {
    let mut dirs = vec![PathBuf::from(".")];
    if let Some(d) = env::current_exe().ok().and_then(|p| p.parent().map(Path::to_path_buf)) {
        dirs.push(d);
    }
    let mut found: Vec<PathBuf> = Vec::new();
    for d in dirs {
        let Ok(entries) = fs::read_dir(&d) else { continue };
        for e in entries.flatten() {
            let p = e.path();
            let ext = p.extension().and_then(|x| x.to_str()).map(str::to_ascii_lowercase);
            if matches!(ext.as_deref(), Some("chd") | Some("cue")) {
                let canon = fs::canonicalize(&p).unwrap_or(p.clone());
                if !found.iter().any(|f| fs::canonicalize(f).ok() == Some(canon.clone())) {
                    found.push(p);
                }
            }
        }
    }
    found.sort();
    found
}

fn pick_disc() -> Result<PathBuf, String> {
    let found = find_discs();
    match found.len() {
        0 => Err(format!("no .chd or .cue found here.\n\n{}", usage())),
        1 => Ok(found[0].clone()),
        _ => {
            println!("Several disc images found:");
            for (i, p) in found.iter().enumerate() {
                println!("  {}. {}", i + 1, p.display());
            }
            print!("Which one is the Japanese Nekketsu Legend Baseballer? ");
            io::stdout().flush().ok();
            let mut line = String::new();
            io::stdin().lock().read_line(&mut line).map_err(|e| e.to_string())?;
            let n: usize = line.trim().parse().map_err(|_| "not a number".to_string())?;
            found.get(n.wrapping_sub(1)).cloned().ok_or_else(|| "no such entry".to_string())
        }
    }
}

fn run(opts: &Options) -> Result<(), String> {
    let input = match &opts.input {
        Some(p) => p.clone(),
        None => pick_disc()?,
    };
    println!("Reading {}", input.display());
    let image = disc::read(&input)?;
    if image.data.len() != SOURCE_SIZE || crc32fast::hash(&image.data) != SOURCE_CRC {
        return Err(format!(
            "{} is not the expected Japanese disc (got {} bytes, CRC32 {:08X}; \
             expected {} bytes, CRC32 {:08X}).",
            input.display(),
            image.data.len(),
            crc32fast::hash(&image.data),
            SOURCE_SIZE,
            SOURCE_CRC
        ));
    }

    let base = if opts.out.as_os_str().is_empty() {
        input.parent().map(Path::to_path_buf).unwrap_or_default()
    } else {
        opts.out.clone()
    };
    let common = base.join("Assets").join("pcecd").join("common");
    for lang in &opts.langs {
        let (patch, name) = match *lang {
            "en" => (PATCH_EN, "Nekketsu Legend - Baseballer (English)"),
            _ => (PATCH_FR, "Nekketsu Legend - Baseballer (French)"),
        };
        println!("Patching ({lang})");
        let target = bps::apply(&image.data, patch)?;
        if opts.chd {
            fs::create_dir_all(&base).map_err(|e| format!("{}: {e}", base.display()))?;
            let file = base.join(format!("{name}.chd"));
            chd_write::write(&file, &target, &image.tracks)?;
            println!("  wrote {}", file.display());
        }
        if opts.pocket {
            let dir = common.join(name);
            disc::write_split(&dir, name, &target, &image.tracks)?;
            println!("  wrote {}", dir.display());
        }
    }
    println!("\nDone.");
    if opts.pocket {
        println!(
            "Pocket: copy the Assets folder from {} to the root of the SD card.",
            base.display()
        );
    }
    println!("Every emulator needs the Super System Card 3.0 BIOS.");
    Ok(())
}

fn main() -> ExitCode {
    let interactive = env::args().len() == 1;
    let code = match parse_args().and_then(|o| run(&o)) {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("{e}");
            ExitCode::FAILURE
        }
    };
    if interactive {
        // Started by a double-click: keep the window open.
        print!("\nPress Enter to close.");
        io::stdout().flush().ok();
        let _ = io::stdin().lock().read_line(&mut String::new());
    }
    code
}
