# Nekketsu Legend Baseballer — reverse-engineering notes

Owning doc for the translation project. Tools live in `tools/`, MAME scripts in `mame/`.

## Disc

- Track 2 (data) starts at absolute frame 3590 (0xE06). Track-2 sector = MAME `READ(6)` frame − 3590.
- `work/track2.iso` is track 2 as 2048-byte user sectors.
- Boot: IPL at sector 2 loads to `$3000`; it reads sector 34 × 48 (main program) into
  Super System Card RAM banks `0x68`–`0x73`: disc sector `s` → bank `0x68 + (s−34)/4`,
  offset `((s−34) % 4) × 2048`.

## Running headless

- `mame pce -cart syscard3.pce -cdrom <chd> -video none -sound none -nothrottle
  -seconds_to_run N -autoboot_script X.lua` — no window, no sound.
- Lua memory accesses use **physical** addresses (21-bit): CD RAM `0x100000`,
  Super System Card RAM `0x0D0000`, work RAM `0x1F0000`, I/O `0x1FE000`.
- Debugger breakpoints use **logical** addresses: add `-debug -debugger none -log`,
  then `cpu.debug:bpset(addr, cond, 'logerror "..." ; go')`; output lands in `error.log`.
  Zero page is logical `$2000`: read ZP `$C4` as `b@20c4`, never `b@c4`.
- `-log` also records every CD `READ(6)` in `error.log`.
- Input recipe: one Run at frame 600 starts the disc; title screen at ~3000;
  Run at ~3600 → START/CONTINUE; ~3900 slot menu; then a long voiced opening.
  Pressing buttons during the System Card screen breaks the run.

## Far-call dispatcher

`$26CD` is `JMP ($4000,X)`; MPR2 = bank `0x69`, so the table is the first 256 bytes of
bank `0x69` (disc sector 38). Observed entries: `X=EC → $56D4` (menu text, ~46k calls),
`X=12 → $432F`, `X=26` (byte-stream glyph draw), `X=8E` (16-bit glyph draw).

## Text formats (three, each needs its own extractor)

1. **16-bit little-endian Shift-JIS words, `0000`-terminated** — menus in the main
   block, e.g. bank `0x70` (logical `$6000`) offset `0x611`: 何番からはじめますか？.
   Also single-byte half-width katakana strings (ｼｮｳﾏ, ｱｲﾃﾏｽ, ﾂｶｴﾏｾﾝ) nearby.
   Printer loop in bank `0x6D`: `00`=end, `FD`=wait, `FE`=cmd, `1x yy`=control.
2. **Byte stream, 7-bit custom charset** — engine at disc sector 566 (loaded at `$8000`):
   `FD` wait, `FE` end-page, `FF` end; byte < `0x80` → glyph via table `$889C` and
   dispatcher `X=26`; `0x8n` → command `n` via jump table `$81AF`.
3. **Big-endian Shift-JIS script with control bytes** — e.g. sector 19 `+0x7EF` onwards:
   `FC` newline, `FD` wait/end-message, `F6 01 … F6 00` speaker name, `F5 xx F7` value
   insert (unconfirmed), `FD FF` end of block.

4. **Quiz** — disc sectors 574–578, file loaded at `$A000`: header of pointers, then
   50 fixed 98-byte records (3 lines × `01 nn` header + 14 LE SJIS words + `0000`),
   separated by `FFFF`. Pointer table at `$A00A` (questions); `$B392` holds 50 pointers
   to answer records of the same 98-byte shape (one choice per line). `$C71A` onwards
   not yet decoded.

Format 2 detail: the byte-stream messages index a dictionary at `$889C` (pointer table,
entries are LE SJIS words).
The voiced cutscenes (e.g. sectors 1311–1697, 2959–3681) are audio/animation, no text.

## Glyph rendering (hook point)

All text reaches the System Card font fetch `EX_GETFNT` (`JSR $E060`) through the
wrapper at offset `0xB45` of bank `0x6C` (disc sector 51), which runs mapped at `$8000`:
break on `$8B45` with condition `mpr4==6c`.
`$C4/$C5` = SJIS code (lo/hi), `$C6/$C7` = 32-byte glyph buffer, `$BE` = size flag.
Codes with high byte `$F0` already branch to a custom-glyph path at `$8BD2`.

Font plan: reserve a code range that the printers pass through untouched (low byte not
`00`, `FD`, `FE`, `1x`), map each code to a pair of characters, and render two 8×16
glyphs (EN/FR set with accents) into the 16×16 buffer. Every text format inherits it.

## Gameplay save state

`mame/sta/pce/hub.sta` (frame 31000 of a fresh boot) does not restore headless: neither
`-state hub` nor `machine:load()` from Lua reaches the game. Replay the input recipe
instead (`mame/explore.lua`, gameplay from frame 31000, ~10 min at -nothrottle).
Button I at gameplay start opens the field menu (アイテム/ステータス/せってい).

## Open

- Engine for format 3 not yet located; no NPC dialogue reached headless yet.
- Field menu, item names and roster screen: source not yet located.
- Proportional EN/FR font: replace the glyph-draw functions behind the dispatcher.

## Translation workflow

- `tools/extract_all.py track2.iso strings.json` → every known string with id, format,
  disc offset and byte capacity. Ids are stable while the extractor's order is unchanged.
- `tr/*.tsv` (`id<TAB>en<TAB>fr`) is the source of truth; `\n` = line break, `~` = no text.
  `tools/apply_tr.py strings.json tr/X.tsv` merges one file.
- `tools/check_layout.py strings.json` must report 0 problems: lab lines ≤ 18 Latin chars
  with value slots kept blank at the JP cell positions; quiz records 3 lines ≤ 28 chars.
