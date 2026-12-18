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

## Applying

1. Patch `game.bin` with one `.bps` file, saving the result as, say, `game_en.bin`.
2. Copy `game.cue` to `game_en.cue` and change its `FILE` line to `"game_en.bin"`.
3. Load `game_en.cue` in an emulator with the Super System Card 3.0 BIOS. To get a CHD
   back: `chdman createcd -i game_en.cue -o game_en.chd`.

## What is translated

Map dialogue, menus, item, skill and enemy names, the baseball commentary, quiz,
shops, inns, the guild, save screens and battle menus. The voiced cutscenes are audio
and stay in Japanese.

Tested headless in MAME: booting to the first room, a map message, and the field menu,
settings, status and item screens. Battles, shops, inns and the Tour menu have not been
seen in the emulator yet; their text was fitted to the Japanese layout from the code.
