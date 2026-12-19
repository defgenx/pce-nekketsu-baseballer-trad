# Nekketsu Legend Baseballer — English and French

A fan translation of 熱血レジェンド ベースボーラー (Nekketsu Legend Baseballer),
a baseball RPG for the PC Engine Super CD-ROM² that only came out in Japanese. This
translation adds English and French versions. The Japanese voices are kept, with English or
French subtitles at the bottom of the screen.

You need your own copy of the Japanese disc. No game data is in this repository or in
the releases.

## Getting the translated game

Download `nekketsu-build` for your system from the
[latest release](https://github.com/defgenx/pce-nekketsu-baseballer-trad/releases):

| System  | File                          |
|---------|-------------------------------|
| macOS   | `nekketsu-build-macos` (Apple silicon and Intel) |
| Windows | `nekketsu-build-windows.exe`  |
| Linux   | `nekketsu-build-linux`        |

It has both translations built in and needs nothing else installed. Put it next to your
Japanese disc and run it (double-click, or from a terminal). It asks what to write:

1. **A CHD file**, for MAME, MiSTer, RetroArch and other emulators that read CHD:
   `Nekketsu Legend - Baseballer (English).chd` and `(French).chd`.
2. **Analogue Pocket folders**: `Assets/pcecd/common/Nekketsu Legend - Baseballer
   (English)/` and `(French)/`, each a cue sheet with one bin per track. Copy the
   `Assets` folder to the root of the Pocket's SD card. Other emulators can also open the
   cue.
3. **Both.**

From a terminal you can choose everything up front:

```
./nekketsu-build                                   # finds the disc, asks for the format
./nekketsu-build game.chd --format chd             # both languages as CHD
./nekketsu-build game.chd --lang fr --format pocket --out /Volumes/POCKET
```

| Option | Values | Default |
|--------|--------|---------|
| `DISC` | the Japanese `.chd`, or a `.cue` with its `.bin` files | the one next to the program or in the current folder (it asks if there are several) |
| `--lang` | `en`, `fr`, `both` | `both` |
| `--format` | `chd`, `pocket`, `both` | asks (`both` when nobody can answer) |
| `--out` | a folder | the disc's folder |

Before patching, it checks that the disc is the right one: the single image chdman
extracts must be 351,934,464 bytes with CRC32 `820B10F0`. Any other disc is refused.

The CHD it writes is uncompressed (about 350 MB per language). Its content and SHA1s
follow the same rules as chdman's, and every CHD reader opens it. To make it smaller:
`chdman copy -i "Nekketsu Legend - Baseballer (English).chd" -o small.chd`.

On macOS the downloaded file is not signed. Run `chmod +x nekketsu-build-macos` and
`xattr -d com.apple.quarantine nekketsu-build-macos` once, or right-click it and choose Open.

Every emulator, and the Pocket's PC Engine CD core, needs the **Super System Card 3.0**
BIOS. That is not included either.

### With a patcher instead

The release also carries the two patches, `nekketsu_legend_baseballer_en.bps` and
`_fr.bps`. They apply to the single image chdman extracts from the Japanese CHD:

```
chdman extractcd -i "Nekketsu Legend - Baseballer (Japan).chd" -o game.cue -ob game.bin
```

1. Patch `game.bin` with one `.bps` file (Flips, beat or ROM Patcher JS), saving it as
   `game_en.bin`. The patcher refuses any other source file.
2. Copy `game.cue` to `game_en.cue` and change its `FILE` line to `"game_en.bin"`.
3. Open `game_en.cue` in an emulator, or make a CHD: `chdman createcd -i game_en.cue -o
   game_en.chd`.

## What is translated

Everything the game writes on screen:
- map dialogue and menus;
- item, skill and enemy names;
- the baseball commentary and the quiz;
- shops, inns, the guild, the save screens and the battle menus.

Latin letters use a new font with lowercase and accents, not the Japanese font's
full-width letters.

The voiced cutscenes keep their Japanese voices and get subtitles: two lines at the
bottom of the picture, timed to the voice. The subtitles come from four independent
transcriptions of the audio:
- Whisper large-v3-turbo and large-v3;
- ReazonSpeech, a separate Japanese model;
- ElevenLabs Scribe, for the lines where the others disagree.

Names and words that sound alike follow the game's own script. The transcripts are not
in the repository; only the English and French lines are (`tr/subs.tsv`).

## What has been tested

These were all tested in MAME, run without a display:
- the whole opening in both languages, with every subtitle showing;
- booting to the first room, a map message, and the field menu, settings, status and
  item screens.

Not yet seen running:
- the subtitles of the later cutscenes;
- battles, shops, inns, the save girl and the Tour menu (their text was fitted to the
  Japanese layout from the code).

Reports of anything wrong are welcome, with roughly where it happened.

## Building it yourself

The translation lives in `tr/` (`id<TAB>en<TAB>fr`, one file per kind of text, plus
`tr/subs.tsv` for the subtitles, and `tr/GLOSSARY.md` for the terms). The tools in `tools/`
are Python, except the builder, which is Rust.

After changing a translation, rebuild everything a release ships with one command:

```
tools/rebuild.sh
```

It checks every file (widths, byte budgets, font and subtitle layout) and merges them.
Then it builds both disc images and regenerates `patches/*.bps`. Last, it builds
`tools/builder/target/release/nekketsu-build` with the new patches built in. It needs the
`work/` folder set up from your own disc, as `docs/NOTES.md` describes ("Translation
workflow"); `work/` never leaves your machine.

To publish, commit the patches and translations, then publish a GitHub release. The
`Builder` workflow builds `nekketsu-build` for macOS, Windows and Linux from that commit
and attaches it, so the binaries always carry the patches in the repository.

`docs/NOTES.md` explains how the game works and how each part of the translation is
inserted, subtitles included.
