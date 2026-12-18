# Nekketsu Legend Baseballer — English and French patches

Fan translation of 熱血レジェンド ベースボーラー (PC Engine Super CD-ROM²).
One patch per language; apply one of them, not both.

- `nekketsu_legend_baseballer_en.bps` — English
- `nekketsu_legend_baseballer_fr.bps` — French

## Source image

The patches apply to the single-file image that `chdman` extracts from the CHD of the
Japanese disc:

```
chdman extractcd -i "Nekketsu Legend - Baseballer (Japan).chd" -o game.cue -ob game.bin
```

`game.bin` must be 351,934,464 bytes with CRC32 `820B10F0`. A patcher that reads BPS
(Flips, beat, or the online ROM Patcher JS) checks this and refuses any other file.

## Analogue Pocket: the builder

Each release also carries `nekketsu-pocket` (macOS, Windows, Linux). It holds both
patches and needs nothing else installed. Put it next to the Japanese CHD (or its
cue/bin files) and run it:

```
./nekketsu-pocket                          # finds the disc next to itself, makes both languages
./nekketsu-pocket game.chd --lang fr --out /Volumes/POCKET
```

It checks the disc, patches it and writes `Assets/pcecd/common/Nekketsu Legend -
Baseballer (English)/` and `(French)/`: one bin per track and a cue sheet, the layout
the PC Engine CD core reads. Copy that `Assets` folder to the root of the SD card (or
give the card as `--out`). The core also needs the Super System Card 3.0 BIOS.

On macOS the downloaded file is not signed: run `chmod +x nekketsu-pocket` and
`xattr -d com.apple.quarantine nekketsu-pocket` once, or right-click it and choose Open.
The source is `tools/pocket/` (`cargo build --release`).

## Applying by hand

1. Patch `game.bin` with one `.bps` file, saving the result as, say, `game_en.bin`.
2. Copy `game.cue` to `game_en.cue` and change its `FILE` line to `"game_en.bin"`.
3. Load `game_en.cue` in an emulator with the Super System Card 3.0 BIOS. To get a CHD
   back: `chdman createcd -i game_en.cue -o game_en.chd`.

## What is translated

Map dialogue, menus, item, skill and enemy names, the baseball commentary, quiz,
shops, inns, the guild, save screens and battle menus. The voiced cutscenes keep their
Japanese voices and get subtitles at the bottom of the picture.

Tested headless in MAME: the opening's subtitles, booting to the first room, a map
message, and the field menu, settings, status and item screens. The subtitles of the
later cutscenes have not been seen in the emulator yet. Battles, shops, inns and the Tour menu have not been
seen in the emulator yet; their text was fitted to the Japanese layout from the code.
