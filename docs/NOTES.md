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

## Text formats (each needs its own extractor)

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
entries are LE SJIS words). The 50 commentary messages have a pointer table at `$8675`.
Commands carry no inline argument; their values come from RAM: `81` player name
(`$3B2C`), `82` team word `0x61 + ($8D & 1)`, `83` skill/enemy name from `($3F8D)`,
`84` number `$3F90`, `85` the other team, `86` number `$3FB0`, `87`/`88` unknown.

5. **Small 8×8 font, one byte per character, `00`-terminated** — field menu, item and
   skill names, roster. Tiles: disc sector 74, 32 bytes per code, shown as VRAM tile
   `0x200 + code`; sectors 98, 586 and 15116 hold identical copies (a battle loads one), and
   `tools/build.py` writes the Latin glyphs into all four. Sector 1590 has the same codes up
   to `3F` and a picture in the kana slots, so it keeps its tiles. Codes `10`–`19` digits, `21`–`3A` A–Z, `40` space, `41`–`46` 。「」、・×,
   `47`–`50` small kana and ー, `51`–`7D` あ…わん, `7E`–`96` voiced kana (`96` ゔ).
   `F0`/`F1` switch hiragana/katakana (the tiles are katakana-shaped), `F2` advance.
   Tables in sectors 46–47 and labels inline in the overlay at sectors 571–573
   (`tools/smallfont.py`, `OVERLAY_LABELS` in `tools/extract_all.py`).
6. **Map scripts** — every map file (sector 2050, then every 68 sectors to 12110, plus
   35144–35180) starts with an 8 KB script bank mapped at `$A000` (bank number in `$2739`,
   the next 8 KB at `$C000`). Header: 12 LE words; word 10 → 16 NPC record pointers,
   word 11 → `FFFF` then the message-pointer table. Printer `$94EE` (bank `0x6D` at
   `$8000`) prints message `$BA` of that table: `00` end, `FD` newline, `FE` page, else an
   LE word, low byte `1x` = control with the high byte as argument (`10:nn` speaker
   portrait, `13:1F`), otherwise SJIS. Window 14 cells × 3 lines. Every message the
   game prints goes through the table (traced). Pointers are often listed twice.
   Bytes after the last table message up to `$BFFF` are leftovers of an older build
   (a second header-less "table" and half-overwritten copies): unused, never written
   at runtime, so they are room for longer text. A message may run past `$BFFF` into the
   next bank (bank 3270, message at `$BE1A` ends at `$C3A6`); the room then ends with it. 7 banks have less than 1.6× their
   text size there (2862, 3270, 3542, 4494, 5310, 7690, 9322).
The voiced cutscenes show no text: pictures plus spoken dialogue (see "Voiced cutscenes").

7. **In-place text** (`tools/ovltext.py`, replaced where it stands, never repacked):
   - Field-menu overlay, sectors 1058–1069, loaded at `$6000` and resident in SSC banks
     `0x74`–`0x76` (unchanged during play; its `FF` tail `$7EAC`–`$7FFF`, 340 B, is
     unused). Overlays 1065–1069 point at its strings with `LDA #lo / STA zp / LDA #hi`,
     so a menu word that outgrows its Japanese length moves to the tail and its
     immediates follow. Menu words (LE SJIS + `0000`); format-6 messages (shop, inn,
     guild, save girl, battle start); half-width labels and the 14 Tour towns (fixed 10).
   - Small menu windows (`X=EA` with x=9, w=3) are one fixed size, 6 cells inside, and
     their words are drawn at column 10, so those words may take 12 characters.
   - Number slots in messages are bytes the game fills in at a fixed offset (`$764E` +8,
     12 B; `$7785` +2, 4 B; inn price `$77BF` +2 holds the ＺＺ placeholder). The text
     before a slot is padded to exactly that offset; slot bytes stay as on the disc.
   - Manga exchange, bank `0x69` `$5839`–`$5948`; the trade message `$588F` gets a bat
     name copied into +8 (`TII $59E5+16k`, 16 B): the six 16-byte LE bat names at
     `$59E5` have no terminator.
   - Battle menus, bank sectors 550–553 at `$8000`: blocks of entries `row col LEtext
     0000`, `FFFF` ends a block. They are reached only through the pointer table
     `$8CB6`–`$8D0B`. Blocks that fit stay in place, padded with spaces; the four at
     `$8F14`–`$8F7F` may move into their merged old space plus `$9FD3`–`$9FFF`.
     `$8F80` is not free: the printer (`$8C65`) copies 14 bytes from it to `$BA`.
   - Half-width strings are drawn through the converter at bank `0x6A` `$92AF`: table
     `$93A0` (sector 42 +`0x13A0`) maps a byte to a small-font code, `#`/`$` prefix
     dakuten/handakuten tables `$9480`/`$94A0`. Every small-font code `0x41`–`0x96` has
     a byte, so Latin text goes through the inverse table with no code change.

### Leftovers

`tools/jpscan.py LANG` builds a language in memory and lists every Japanese run it leaves
byte-identical, skipping the dead areas below. On a full build it lists only dead copies
of map text that is translated where the game reads it (after a bank's last message, or
in a bank whose table is empty), plus binary data that decodes as kana.

Leftovers of other builds, not translated: sectors 0–2 (IPL, must stay as is), 19–21
(a four-doctor weapons lab with BP prices; the game's lab is the Cyborg Lab in map
dialogue), 30–31 (mecha weapon list), 4404–4425 (robot garage), 4804–5028 (a floating-city
kiosk), 7682–7685 (gun and holy-sword lines). None is in a file table or loaded. Map script banks
whose message table is empty (for example sector 6058) hold only text of an older build.

## Voiced cutscenes

- The voice is ADPCM streamed from the data track with `AD_CPLAY` (`$E03F`), rate code
  `0E` (16 kHz), one clip per scene; pictures are drawn meanwhile, with no on-screen text.
- Scene commands are run by bank `0x6E` at `$8000` (jump table `$8110`, type in the first
  byte, record pointer `$D0`): `00` CD_READ into RAM banks from `$BC` (mode 6), `01`
  CD_READ straight to VRAM (mode `$FF`: sector, VRAM address, sector count, sector
  offset), `02` voice (`$81CF`: AD_RESET, then flag 0 = AD_TRANS, 1 = AD_CPLAY at
  `$8267` with the sector in `$FC`–`$FE`, length `$F8`/`$F9`, rate `$FF`; it then waits
  on AD_STAT). A voice record is `02`, flag, base sector (3 bytes, big-endian), length in
  sectors (2, big-endian), rate, sector offset (2, big-endian). Sector 35 holds 50 of
  them, one every 29 bytes from `+0x0F0` to `+0x67D`, each followed by that scene's
  `01` and `00` loads: clips from sector `0x410F` on, about 86 minutes in all; the opening
  is clips 42–47 (`+0x5B2` on). The boot jingle is a separate clip at sector 1698. A clip
  still streaming is cut by the next scene's AD_RESET (clip 42 plays 158.7 s of 177).
- `tools/adpcm.py ISO SECTOR COUNT RATE OUT.wav` decodes a clip (MSM5205, high nibble
  first), e.g. for transcription.
- AD_STAT (`$F6DB`) reports a voice playing when `$180D` bit 5 or `$180C` bit 3 is set;
  map scripts wait on it (`$891A`). MAME does not resume the stream from a save state,
  so voice timing is only seen in runs from boot.
- Screen: the BAT is 64×64 entries (VRAM `$0000`–`$0FFF`), CR is `$C8` (no raster
  interrupt), VDW 240 lines, so a 32 × 30 window of one quadrant shows. Scenes draw the
  next picture in another quadrant and move BXR / BYR between `$000` and `$100` (the
  main thread writes `$220C` / `$2210` early in a frame, the BIOS applies them at the
  next vsync). Pictures fill rows 7–22 of the quadrant (y 56–183); rows 0–6 and 23–29 are
  black, all entries one blank tile (`0x300` in the opening). Some scenes fill the whole
  quadrant, e.g. with a stripe texture under sprite characters. The sprite table is
  copied to VRAM `$1000` each frame.
- VRAM is full during scenes: each scene loads up to `0x14` sectors from `$3000`, and
  tiles `0x80`–`0x37F` hold other graphics; no 16-tile group is free through the whole
  opening. BG palettes 4–15 are unused (BAT entries use 0–1).
- Main loop (bank `0x69` at `$4000`): `$41C2` runs the frame, sets `$08` = 1 and spins
  until the vsync hook (`$2208` → `$4107` → `$42A5`) has run the module's vsync code
  (`$200E`, MPR3–6 and `$F7` saved) and cleared `$08`. VRAM work there does not race the
  main thread. The BIOS vsync writes CR/BXR/BYR from `$F3`/`$220C`/`$2210` and restores
  the register select from `$F7` before RTI.
- MAME Lua: VDC register writes made with ST0/ST1/ST2 go through the CPU `io` space
  (4 addresses), `STA $0000`–`$0003` through program `0x1FE000`; an error inside a tap
  callback is dropped silently.
- Free RAM still `FF` in every saved state, cutscenes included (field, menus, opening):
  bank `0x68` +`0x11CC`, `0x69` +`0x1CF3`, `0x6A` +`0x1D6D`, `0x71` +`0x1000`. In the
  translated build `0x6B` +`0x1A89` is in use. CD RAM banks `0x86`–`0x87` are all zero.
- Disc: the last 150 sectors of the data track (37678–37827) are zero and read by nothing.

## Cutscene subtitles

`tools/subs.py` (runtime `tools/subs.s`, assembled by `tools/asm6280.py`) is the last
step of `build.py`; it refuses to write anywhere that is not still `FF` (or zero, on disc).

- Text: `tr/subs.tsv`, one line per spoken line: clip index (sector 35 table), start and
  end in seconds from the clip's first sample, EN, FR. Times come from local Whisper
  transcripts (word timings); transcripts and Japanese text stay out of the repo.
- Hearing check: Whisper large-v3-turbo and large-v3, then ReazonSpeech k2 v2 (local,
  Japanese TV audio, no vocabulary prompt), compared per line as kana readings. Lines
  where v3 and ReazonSpeech match under 0.75, and speech ReazonSpeech found between
  lines, went to ElevenLabs Scribe (about 10 min of audio, 0.3 credit/s). The game
  script settles names and homophones (seisenshu "Holy Player", Chonwa, Arrow 75,
  Seaman Lariat). Whisper also writes text over music ("thanks for watching"); none is kept.
  ReazonSpeech drops the first words of audio that starts on speech: decode each line's
  own window (0.5 s before, 0.4 s after) with 0.5 s of silence around it, never its own
  segments. Scribe hears a short or unclear spot better with about 20 s around it.
  A line wider than 236 px wraps; more than two lines become several screens, the time
  split by length. Cues show `LEAD` frames early, linger `TAIL`, last at least `MIN_LEN`.
  Whisper starts a line 0.28 s before its speech energy rises (median over 224 lines;
  ends 0.08 s), so starts are moved `WHISPER_LATE` later. The voice clock starts within
  a frame of the first ADPCM sample (MAME, opening clips).
- Disc: one block per clip from sector 37678 on: `SB`, cues, `FF FF`. Cue = start and
  end frame (little-endian, from the moment AD_STAT reports the voice playing), payload
  size, payload: first line (0 top, 1 bottom), then per line x, glyph codes (index + 2),
  `01` next line / `00` end. A block is at most 8 KiB.
- Hooks: `$8267` (bank `0x6E`, the scene's `JSR AD_CPLAY`, main thread) goes to
  `play_entry` (bank `0x69`, `$5CF3`, with the clip table), which looks the clip's sector
  up and CD_READs its block into CD RAM bank `0x87` at `$A000`, then calls AD_CPLAY.
  `$4107` (vsync hook) goes to `vs_entry`, which runs the game's hook, then the subtitle
  frame with banks `0x71` (font at `$9000`, storage and band tables at `$9A00`), `0x87`
  (cues) and `0x68` (code and variables, `$D1CC`) mapped at MPR4–6; `$D0`–`$D9` and
  `$F7` are saved.
- Screen: the text is 2 lines × 240 px in rows 24–27, columns 1–30 of the BAT quadrant on
  screen (see "Voiced cutscenes"). Column c of line 0 is planes 0–1 of tile c, line 1
  planes 2–3; band row k uses BG palette 12+k, whose colour i is white when bit k of i is
  set (the cutscene pictures only use BG palette 0; an entry on screen with palette 12–15
  blocks the claim). A scroll that is not a multiple of 256 hides the text.
- Storage of the 30 tiles, tried in order each claim: rows 0–6 and 24–31 of the quadrant
  beside, below or diagonal to the one on screen, used as tiles, which must hold the
  entry of BAT row 23; else VRAM tiles `$7A0`, else `$3A0`, which must be zero and
  unreferenced on screen. The band must hold the row-23 entry too, except in the last two tries (overlay): a quadrant
  filled with a texture has no free band, so the band covers it and its 120 entries are
  kept to put back. Overlay needs the band unchanged since the previous failed round (8
  frames), so a picture being drawn is never covered. While text is on screen a raster split
  (`rcr_irq`, `$220A` hook) turns sprites off from its first line to the band's end, so
  they never cover it; the game's hook and `$F5` flags come back when the text goes.
- The next cue is drawn ahead into `RENDERBUF` (font bank, before the tables), `RGLYPHS`
  glyphs a frame, so a cue starts with its tiles ready. A frame does at most one heavy step
  (release, the BAT scan, `TRIESPF` claim tries with the upload): a hook that outlasts the
  frame lets the BIOS write the scroll mid-picture, which shows a strip of the picture in
  the band for a frame.
- It claims only while the main loop is idle (`$08` was set). Each idle frame it compares
  the band and all storage words with what it wrote: if the scene took either, it gives
  back only the words still holding its data, then claims again in the same frame when
  only the storage was taken or on the first band loss of a cue (a new picture), else
  `LOSTWAIT` frames later; a failed claim retries after 8. On a flip it gives the band back at once, storage top
  rows first (they may be on screen next), then claims the new quadrant and re-uploads.
- State: 0 off, 1 loading, 2 armed (waits ≤ `GIVEUP`×256 frames for the voice), 3
  running; it stops after `QUIET` frames without voice (end, skip or next scene) or when
  the `SB` mark is gone.
- A line spoken while the game loads the next scene (main loop busy to the clip's end)
  can never be claimed: its start in `tr/subs.tsv` goes before the load (clip 46's last line).
- MAME check: `mame/substest.lua` (cut.lua inputs) logs the state each `EVERY` frames,
  with `VARS` as the test build prints it; `mame/bandscan.lua` (`bandrun.sh`) counts text
  and picture pixels in the band on every frame. The opening (frames 4000–26200 with
  `cut.lua`) has 63 cue windows: all show, text on 98.3% of their frames (the claim frames
  and the wait after a second band loss in a cue), and no frame has picture in the band at
  a cue change; picture there is only the full-screen texture scenes around the overlay. Save states do not carry a playing voice, so runs start at boot.
  MAME also stops AD_CPLAY after the first 64 KiB of ADPCM (8.2 s at 16 kHz; the audio
  goes silent too), so a test build (`SUBS_MAME=1 tools/build.py …`, `STICKY`) keeps a
  started voice "playing" until the next clip. Never release a test build.

## Glyph rendering (hook point)

All text reaches the System Card font fetch `EX_GETFNT` (`JSR $E060`) through the
wrapper at offset `0xB45` of bank `0x6C` (disc sector 51), which runs mapped at `$8000`:
break on `$8B45` with condition `mpr4==6c`.
`$C4/$C5` = SJIS code (lo/hi), `$C6/$C7` = 32-byte glyph buffer, `$BE` = size flag.
Codes with high byte `$F0` already branch to a custom-glyph path at `$8BD2`.

If `$BE` ≠ 0 the wrapper fetches a 12×12 glyph (12 rows of 2 bytes into buffer + 4;
`$C3` bit 0 shifts rows right by 4 for a 12-px advance); menus and map text use it.

## Pair font

Two Latin characters per 12×12 cell (`tools/pairfont.py`, `tools/pairhook.py`), proven
in game on map 2050's manga message (`mame/navrun.sh` with `POKE=`).

- Codes: LE word, lo `0x40`–`0xFC`, hi `0xE0`–`0xEF` then `0xF1`–`0xF9` (4725 codes).
  Every printer passes these through; `F0xx` keeps the game's own custom glyph.
- Text is cut into 2-character chunks per line; each distinct chunk is one code, so a
  line of 14 cells holds 28 characters.
- Hook: `$8B61` (`LDA $C5 / CMP #$F0`) becomes `JMP $9DF0`; the routine at bank `0x6C`
  +`0x1DF0` sends codes below `E0` to the BIOS path (`$8B6A`), `F0` to `$8BD2`, and
  builds pair cells itself, then joins the odd-cell shift at `$8B93`. It maps the data
  bank into MPR5 (interrupts off) and restores it.
- Data: bank `0x70` +`0xAB0`: 14 row planes × 128 bytes (row `r` of glyph `g` at
  `r*128 + g`, 6 px in bits 7–2), then the pair table (2 glyph ids per code).
  One language per patch.
- Vertical placement: the glyph buffer is 16 rows (4 header bytes = rows 0–1, then
  2 bytes per row); the BIOS 12×12 path fills rows 2–13, and lines are 16 px apart.
  On screen a buffer row `r` is cell row `r − 2`, so only cell rows 0–13 can hold ink.
  The menu cursor is UI tile `0x202`, put by the menus in the cell's lower tile row
  (cell rows 8–15). Its 7-row arrow sat low against Latin text, so `tools/build.py`
  redraws it with 5 rows (cell rows 8–12) in all 5 copies of the UI tile set (sectors 74,
  98, 586, 1590, 15116). Latin glyphs are drawn 3 rows lower than their 12-row source:
  capitals on cell rows 4–11, x-height 6–11, descenders down to row 13. A 3-row descender
  (p q y ç Ç) loses one of its two equal middle rows. The hook writes 14 rows. `$8B93`
  shifts odd cells only for rows 2–13, so the hook shifts rows 14–15 itself first.
- 16×16 glyphs (`$BE` = 0): `$8B49` jumps to a second hook entry; a pair code gets the
  same 32-byte cell (rows 0–1 blank) and no odd-cell shift, any other code goes back to
  the BIOS fetch at `$8B4D`. No text has been seen using this size; without it a pair
  code would come out as the kanji with that Shift-JIS value.
- The map printer (`$95B8`, bank `0x6D`) means to draw code `E3C4` as custom glyph
  `F000` (翔, from the hero's name), but it tests only the high byte of `code − E3C4`.
  So every code from `E3C4` to `E4C3` comes out as 翔 in map text and format-6
  messages. The pair allocator never hands out those 189 codes (`RESERVED` in
  `tools/pairfont.py`). No other printer on the disc has this test.

Free SSC RAM (`FF` padding of the main program, unchanged in gameplay): bank `0x68`
+`0x11CC` (3636 B), `0x69` +`0x1CF3` (781 B), `0x6A` +`0x1D6D` (659 B), `0x6B` +`0x1A89`
(1399 B, filled by the rebuilt name bank, `tools/nameinsert.py`), `0x6C` +`0x1DF0` (528 B, hook), `0x70` +`0xAAF` (5457 B, data), `0x71`
+`0x1000` (4096 B). Through a whole battle only our own code writes them (write watchpoints,
`mame/nav.lua` `WPADDR`), and the game writes none of CD RAM bank `0x87`.

## Gameplay save state

`mame/sta/pce/hub.sta` is the hero's room in map 2050 (first gameplay screen). Load it
from Lua (`machine:load("hub")`) with a large `-seconds_to_run`: emulated time jumps to
the state's ~518 s, and a smaller limit ends the run at once.
`mame/navrun.sh DIR PATH` runs `mame/nav.lua` from that state: walks to coordinates or
holds buttons, snapshots, and logs printer/glyph calls. Hero position: `$2042` (X) and
`$2044` (Y), 16-bit. Button I in the room opens the field menu (アイテム/ステータス/せってい).
The Prez stands left of the doorway (`door.sta`, hero at 168,240) and blocks the exit
until spoken to: face left, press I, then I once per page. The page wait (`$9543`)
polls bit 0 of `$2D` (button I, newly pressed), so a press only counts while it spins
there. `talked.sta` is after her lines; `manga.sta` holds the manga with the item menu open.
Without a state, replay the boot inputs (`mame/explore.lua`); the frame 28000–36000 room
is reached only after the intro (~10 min at -nothrottle).

## Open

- Engine for format 3 not yet located.
- Quiz data from `$C71A` not decoded.
- Battles are reached from a state saved outside town (`mame/play.sh` autosaves while a
  person plays). From boot in MAME the hero can't leave the first room: the Prez stays in
  the exit gap after her talk, on the Japanese disc too. Battles start from map events:
  the event interpreter (`$9973`, jump table `$997C`, type `$BD & 0x1F`) runs type 22 at
  `$9C18`, which reads the event's battle bytes (+`0x17` kind, 5 = encounter shown by
  `$9CC3`) and returns the kind in `$BB`. Battle menu entries still keep their Japanese
  width.
- Subtitles of clips 0–41 are unseen (they need game progress). Clips 39, 48 and 49 are
  mostly music, so their lines were left out; Whisper heard words in the music.

## Translation workflow

- `tools/extract_all.py track2.iso strings.json` → every known string with id, format,
  disc offset and byte capacity. Ids are stable while the extractor's order is unchanged.
- `tr/*.tsv` (`id<TAB>en<TAB>fr`) is the source of truth; `\n` = line break, `~` = no text.
  `tools/apply_tr.py strings.json tr/X.tsv` merges one file.
- `tools/check_layout.py strings.json` must report 0 problems: lab lines ≤ 18 Latin chars
  with value slots kept blank at the JP cell positions; quiz records 3 lines ≤ 28 chars.
- Ids: 0–4 menus, 5–102 dictionary, 103–126 lab, 127–226 quiz, 227–276 commentary,
  277–566 small font, 567–1541 map messages, 1542–1926 name tables, 1927– in-place text
  (format 7). New formats are appended at the end.
- `tools/check_tsv.py strings.json tr/X.tsv` must report 0 problems for every file: it
  checks widths, byte budgets (format 7 encodes each line), slots, codes and font charset.
- `tools/build.py LANG work` writes `work/game_LANG.bin/.cue`: map banks, commentary,
  names, quiz, in-place text, small-font tiles, then the pair hook (last: the pair table
  holds exactly the pairs the texts use). `chdman createcd` makes the CHD for MAME.
- `tools/mkbps.py work/game.bin work/game_LANG.bin patches/…_LANG.bps` writes a patch
  (`--apply` checks it). `tools/rebuild.sh` runs every check, merge, build and patch
  for both languages, then builds `tools/builder/` (Rust, `nekketsu-build`), which
  embeds both patches. It rebuilds the chdman single image from the CHD or a cue (CHD
  audio is big-endian, tracks padded to 4 frames), checks CRC32 `820B10F0`, and writes
  the patched image as an uncompressed CHD v5 (`chd_write.rs`, track types `MODE1_RAW`
  / `AUDIO`, metadata strings as chdman writes them) and/or as Pocket split bins.
  `NEKKETSU_JP_CHD=… cargo test --release -- --ignored` rewrites the Japanese disc and
  must give back its SHA1s. `.github/workflows/builder.yml` builds it on each published
  release and attaches the binaries (run it by hand with a tag for an existing release).
- Commentary (sector 566): the dictionary pool and the name tables must each stay
  contiguous (a length is the next pointer minus this one); messages are individually
  pointed. `tools/cmsginsert.py` splits segments into shared dictionary pieces (all but
  the last of even length) and puts messages in `$86D9`–`$9314` first, spilling into the
  `FF` tail `$9DB0`–`$A000` only when needed (nothing writes the tail during a battle; the
  disc read of the next file overwrites it after). Each message ends `FE FF` as on the
  disc: `$803E` copies a message to the buffer at `$3AC0` up to its `FF`, and without one
  the copy runs over RAM up to `$4100` (the vsync hook), which hangs the battle.
