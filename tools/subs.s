; Cutscene subtitles: how it works is in docs/NOTES.md ("Cutscene subtitles").
; tools/subs.py assembles this with HOOK_ORG, CODE_ORG, FONT_BANK, CODE_BANK, CUE_BANK,
; CUEBUF, VTA, VTB, LOSTWAIT, FONT_W/LO/HI, NCLIPS, QUIET, GIVEUP and STICKY defined, and appends the tables.

; ---- bank $69 (always mapped at $4000): entry points --------------------------------
        .org HOOK_ORG
vs_entry:                       ; user vsync hook ($4107 jumps here)
        LDA $08                 ; nonzero: the main loop is waiting for this frame
        PHA
        JSR $42A5               ; the game's hook
        PLX
        TMA #$10
        PHA
        TMA #$20
        PHA
        TMA #$40
        PHA
        LDA #FONT_BANK
        TAM #$10
        LDA #CUE_BANK
        TAM #$20
        LDA #CODE_BANK
        TAM #$40
        LDA $F7
        PHA
        TII $20D0,zsave,10
        TXA
        JSR frame
        JSR mask
        TII zsave,$20D0,10
        PLA
        STA $F7
        STA !$0000
        PLA
        TAM #$40
        PLA
        TAM #$20
        PLA
        TAM #$10
        RTS

rcr_irq:                        ; BIOS hsync hook ($220A, set by mask): sprites off at the
        ST0 #5                  ; first raster line, back on at the second
        LDA rc_phase
        BNE .on
        LDA $F3
        AND #$BF
        STA !$0002
        LDA $F4
        STA !$0003
        ST0 #6
        LDA #<RCBOT
        STA !$0002
        LDA #>RCBOT
        STA !$0003
        INC rc_phase
        RTS
.on:    LDA $F3
        STA !$0002
        LDA $F4
        STA !$0003
        ST0 #6
        LDA rc_top
        STA !$0002
        LDA rc_top+1
        STA !$0003
        STZ rc_phase
        RTS
; Sprites are drawn over the background, so they would cover the text: while it is on
; screen, a raster split (rcr_irq) turns them off from the cue's first text line to the
; band's end. CR and RCR are written here too, as the BIOS has already set this frame's.
mask:   LDA st_shown
        BEQ .off
        JSR quad
        BCS .off
        CMP st_q
        BNE .off
        LDA rc_on
        BNE .set
        LDA $F5
        STA rc_f5
        LDA $220A
        STA rc_vec
        LDA $220B
        STA rc_vec+1
        LDA #<rcr_irq
        STA $220A
        LDA #>rcr_irq
        STA $220B
        LDA $F5
        ORA #$C0                ; bit 6: call $220A; bit 7: BIOS leaves the scroll alone
        STA $F5
        INC rc_on
.set:   LDX st_line0
        LDA rctop_lo,X
        STA rc_top
        LDA rctop_hi,X
        STA rc_top+1
        STZ rc_phase
        LDA $F3
        ORA #$04                ; raster interrupt on
        STA $F3
        BRA .cr
.off:   LDA rc_on
        BEQ .x
        STZ rc_on
        LDA $F5
        AND #$3F
        STA st_t
        LDA rc_f5
        AND #$C0
        ORA st_t
        STA $F5
        LDA rc_vec
        STA $220A
        LDA rc_vec+1
        STA $220B
        LDA $F3
        AND #$FB
        STA $F3
.cr:    ST0 #5
        LDA $F3
        STA !$0002
        LDA $F4
        STA !$0003
        ST0 #6
        LDA rc_top
        STA !$0002
        LDA rc_top+1
        STA !$0003
.x:     RTS
rctop_lo: .db <RCTOP0,<RCTOP1
rctop_hi: .db >RCTOP0,>RCTOP1

rc_on:    .db 0                 ; the split is installed
rc_phase: .db 0                 ; 0: next raster line is the band top
rc_top:   .dw 0                 ; RCR of the first masked line
rc_f5:    .db 0                 ; BIOS hook flags and vector before mask took them
rc_vec:   .dw 0

play_entry:                     ; the scene's JSR AD_CPLAY ($8267) comes here
        TMA #$20
        PHA
        TMA #$40
        PHA
        LDA #CUE_BANK
        TAM #$20
        LDA #CODE_BANK
        TAM #$40
        JSR load
        PLA
        TAM #$40
        PLA
        TAM #$20
        JMP $E03F

; clip table (subs.py replaces the next line)
; @CLIPS

; ---- bank $68 at $C000 (MPR6) ------------------------------------------------------
        .org CODE_ORG

ZP_GP  = $D0                    ; glyph rows (vs_entry saves $D0-$D9)
ZP_BP  = $D2                    ; tile buffer at the glyph's column
ZP_BP2 = $D4                    ; the next column
ZP_T   = $D6                    ; shifted glyph row: left, right part
ZP_TP  = $D8                    ; cue pointer

NTILES = 30

; --- main thread: a scene starts a voice clip ($F8-$FF hold AD_CPLAY's arguments) ----
load:
        PHP
        SEI
        STZ st_state
        STZ st_want
        STZ st_rend+1
        STZ st_seen
        STZ st_pdone            ; RENDERBUF may hold the last clip's cue at the same address
        STZ st_rgo
        PLP
        LDX #NCLIPS-1
.next:  LDA $FE
        CMP clip_lo,X
        BNE .no
        LDA $FD
        CMP clip_mid,X
        BNE .no
        LDA $FC
        CMP clip_hi,X
        BEQ .found
.no:    DEX
        BPL .next
        RTS
.found: LDA #1                  ; loading: vsync keeps off the buffer
        STA st_state
        TII $20F8,st_args,8
        LDA sub_hi,X
        STA $FC
        LDA sub_mid,X
        STA $FD
        LDA sub_lo,X
        STA $FE
        LDA sub_cnt,X
        STA $F8
        STZ $F9
        LDA #<CUEBUF
        STA $FA
        LDA #>CUEBUF
        STA $FB
        LDA #1                  ; CD_READ: _al sectors to address _bx
        STA $FF
        JSR $E009
        TAY
        TII st_args,$20F8,8
        CPY #0
        BNE .fail
        JSR magic
        BNE .fail
        PHP
        SEI
        LDA #<(CUEBUF+2)
        STA st_ptr
        LDA #>(CUEBUF+2)
        STA st_ptr+1
        STZ st_wait
        STZ st_wait+1
        LDA #2
        STA st_state
        PLP
        RTS
.fail:  STZ st_state
        RTS

magic:                          ; Z set while the cue block is in place
        LDA CUEBUF
        CMP #$53
        BNE .x
        LDA CUEBUF+1
        CMP #$42
.x:     RTS

; --- vsync: A = nonzero when the main loop is idle ----------------------------------
frame:
        STA st_idle
        LDA st_state
        CMP #2
        BEQ .armed
        CMP #3
        BEQ .run
        JMP sync
.armed: JSR busy                ; wait for the voice to start
        BNE .start
        INC st_wait
        BNE .w
        INC st_wait+1
.w:     LDA st_wait+1
        CMP #GIVEUP
        BCC .o
        STZ st_state
.o:     JMP sync
.start: LDA #3
        STA st_state
        STZ st_clock
        STZ st_clock+1
        STZ st_quiet
        JMP sync
.run:   JSR magic
        BNE .stop
        INC st_clock
        BNE .c
        INC st_clock+1
.c:     JSR busy
        BEQ .sil
        STZ st_quiet
        BRA .cues
.sil:   INC st_quiet            ; the voice ended or was cut
        LDA st_quiet
        CMP #QUIET
        BCC .cues
.stop:  STZ st_state
        STZ st_want
        STZ st_rend+1
        STZ st_pdone
        STZ st_rgo
        JMP sync
.cues:  LDA st_want             ; shown cue over?
        BEQ .adv
        LDA st_clock
        CMP st_end
        LDA st_clock+1
        SBC st_end+1
        BCC .adv
        STZ st_want
.adv:   LDA st_ptr              ; cues are in start order; st_ptr is the next one
        STA ZP_TP
        LDA st_ptr+1
        STA ZP_TP+1
        LDY #1
        LDA (ZP_TP),Y
        CMP #$FF                ; end of block
        BEQ sync
        LDA st_clock
        CMP (ZP_TP)
        LDA st_clock+1
        SBC (ZP_TP),Y
        BCC sync                ; not started yet
        LDY #2
        LDA st_clock
        CMP (ZP_TP),Y
        INY
        LDA st_clock+1
        SBC (ZP_TP),Y
        BCS .skip               ; already over
        LDY #2
        LDA (ZP_TP),Y
        STA st_end
        INY
        LDA (ZP_TP),Y
        STA st_end+1
        LDA ZP_TP
        CLC
        ADC #5
        STA st_rend
        LDA ZP_TP+1
        ADC #0
        STA st_rend+1
        LDA #1
        STA st_want
.skip:  LDY #4                  ; next cue: 5 header bytes + payload
        LDA (ZP_TP),Y
        CLC
        ADC #5
        ADC st_ptr
        STA st_ptr
        BCC .adv
        INC st_ptr+1
        BRA .adv

; One frame does at most one heavy step (release, the screen scan, claim tries + upload)
; and then a render step only if it did none: more would make the hook outlast a frame,
; and the BIOS would then write the scroll mid-picture.
sync:   STZ st_heavy
        JSR vsync
        LDA st_heavy
        BNE .x
        JMP prep
.x:     RTS

; Draw ahead into RENDERBUF, a step per frame, idle or not (RAM only): the cue waiting to
; be shown (st_rend), else the next one (st_ptr), so a cue starts with its text ready.
prep:   LDA st_state
        CMP #2
        BCC .x
        LDA st_rend+1
        BEQ .next
        LDX st_rend
        LDY st_rend+1
        BRA .tgt
.next:  LDA st_ptr
        STA ZP_TP
        LDA st_ptr+1
        STA ZP_TP+1
        LDY #1
        LDA (ZP_TP),Y
        CMP #$FF                ; no cue left in the block
        BEQ .x
        LDA st_ptr
        CLC
        ADC #5
        TAX
        LDA st_ptr+1
        ADC #0
        TAY
.tgt:   CPX st_pnext
        BNE .new
        CPY st_pnext+1
        BEQ .same
.new:   STX st_pnext
        STY st_pnext+1
        STZ st_rgo
        STZ st_pdone
.same:  LDA st_pdone
        BNE .x
        JSR render
        BCC .x
        INC st_pdone
.x:     RTS

; Bring VRAM in line with st_want, only while the main loop is idle. The BAT is 64 x 64:
; the text sits in the quadrant on screen, its tiles in the quadrant beside it or in VRAM.
vsync:
        LDA st_scan             ; the scan is usable only by the next idle frame
        STA st_scanok
        STZ st_scan
        LDA st_idle
        BNE .go
        RTS
.go:    LDA st_shown
        BEQ .draw
        JSR quad
        BCS .rel
        CMP st_q
        BNE .rel                ; flipped: the storage may show from this frame
        JSR check
        LDA st_bandok
        BEQ .lost
        LDA st_storok
        BNE .kept
        STZ st_retry            ; only the storage was taken: move it next frame
        BRA .rel
.lost:  LDA #1                  ; the scene took the band: claim again now the first time
        STA st_lost             ; in a cue (a new picture), later after that
        STZ st_retry
        LDA st_losses
        INC st_losses
        CMP #0
        BEQ .rel
        LDA #LOSTWAIT
        STA st_retry
        BRA .rel
.kept:  LDA st_want
        BNE .draw
.rel:   INC st_heavy
        JMP release
.draw:  LDA st_rend+1
        BEQ .show
        LDA st_pdone            ; drawn ahead (prep)?
        BEQ .r1
        LDA st_pnext
        CMP st_rend
        BNE .r1
        LDA st_pnext+1
        CMP st_rend+1
        BEQ .drawn
.r1:    RTS
.drawn: TII RENDERBUF,tilebuf,NTILES*32
        LDA st_rend
        STA ZP_TP
        LDA st_rend+1
        STA ZP_TP+1
        LDA (ZP_TP)             ; first line of the cue: 0 top, 1 bottom
        STA st_line0
        STZ st_rend+1
        STZ st_lost
        STZ st_losses
        LDA #1
        STA st_dirty
        LDA st_shown
        BNE .show
        RTS                     ; claim from the next frame
.show:  LDA st_want
        BEQ .r0
        LDA st_shown
        BEQ .claim
        LDA st_dirty
        BEQ .pal
        JSR uptiles             ; storage checked this frame: still ours
        STZ st_dirty
.pal:   JSR palok
        BEQ .r0
        JMP palettes
.r0:    RTS
.claim: LDA st_retry             ; a failed or lost claim waits a few frames
        BEQ .try
        DEC st_retry
        RTS
.try:   LDA st_scanok
        BNE .tries
        STZ st_lost
        JSR quad
        BCS .ret
        STA st_q
        JSR batscan
        LDA #1                  ; the scan and one try fit in a frame, the rest wait
        STA st_n
        LDX #0
        BRA .go1
.tries: JSR quad
        BCS .ret
        CMP st_q
        BNE .ret                ; flipped since the scan: scan again
        LDA #TRIESPF
        STA st_n
        LDX st_i
.go1:   INC st_heavy
.t:     STX st_i
        LDA tries,X
        AND #$80
        STA st_over
        LDA tries,X
        AND #$10
        BEQ .vt
        LDA tries,X             ; a BAT quadrant: st_q XOR the low bits
        AND #3
        EOR st_q
        BRA .k
.vt:    LDA tries,X
        AND #$07
.k:     TAX
        JSR setmode
        JSR claim
        BCC .up
        LDX st_i
        INX
        CPX #NTRIES
        BEQ .fail
        DEC st_n
        BNE .t
        STX st_i
        INC st_scan             ; more tries next frame
        RTS
.fail:  JSR saveband            ; the next overlay try needs this band unchanged
        LDA #8
        STA st_retry
        RTS
.up:    JSR upload
        LDA #1
        STA st_shown
        STZ st_dirty
.ret:   RTS

busy:                           ; Z clear while a voice plays (AD_STAT's test)
        LDA !$180D
        AND #$20
        BNE .b
        LDA !$180C
        AND #$08
        BNE .b
        LDA st_seen             ; STICKY=$FF (MAME tests only): once started, still playing
        AND #STICKY
        RTS
.b:     STA st_seen
        RTS

quad:                           ; C clear and A = quadrant on screen (bit 0 BXR / 256, bit 1
        LDA $220C               ; BYR / 256) when both scroll values are multiples of 256
        ORA $2210
        BNE .no
        LDA $2211
        AND #1
        ASL A
        STA st_w
        LDA $220D
        AND #1
        ORA st_w
        CLC
        RTS
.no:    SEC
        RTS

; Claim attempts, in order: $1x the BAT quadrant st_q XOR x (beside, below, diagonal),
; 4 and 5 VRAM tiles VTA and VTB; bit 7: overlay, the band covers a band that is not blank.
tries:  .db $11,$12,$13,4,5,$84,$85
NTRIES = 7
TRIESPF = 2                     ; claim tries per frame
RGLYPHS = 16                    ; glyphs drawn per frame
RCTOP0 = 64+192-2               ; raster counter: 64 + screen line; a split takes effect a
RCTOP1 = 64+208-2               ; line late, so it starts 2 lines above the text line
RCBOT = 64+224                  ; sprites back after the band (rows 24-27)

setmode:                        ; X = storage set (0-3 BAT quadrant, 4 VTA, 5 VTB)
        STX st_k
        LDA toffs,X
        STA st_toff
        CLC
        ADC #NTILES
        STA st_tend
        LDA st_q
        ASL A
        ASL A
        STA st_boff
        RTS
toffs:  .db 0,NTILES,2*NTILES,3*NTILES,4*NTILES,5*NTILES

; --- VRAM; the register select is mirrored in $F7 for the BIOS interrupt ---------------
vwrite:                         ; MAWR = Y:A, select VWR
        PHA
        LDA #0
        STA $F7
        ST0 #0
        PLA
        STA !$0002
        STY !$0003
        LDA #2
        STA $F7
        ST0 #2
        RTS
vread:                          ; MARR = Y:A, select VRR
        PHA
        LDA #1
        STA $F7
        ST0 #1
        PLA
        STA !$0002
        STY !$0003
        LDA #2
        STA $F7
        ST0 #2
        RTS
peek:                           ; st_w = word at Y:A
        JSR vread
        LDA !$0002
        STA st_w
        LDA !$0003
        STA st_w+1
        RTS

bandours:                       ; Z set when the band holds our entries and row 23 its claim value
        LDX st_q
        LDA sent_lo,X
        LDY sent_hi,X
        JSR peek
        LDA st_w
        CMP st_blank
        BNE .x
        LDA st_w+1
        CMP st_blank+1
        BNE .x
        LDX st_boff
        LDA band_lo,X
        LDY band_hi,X
        JSR peek
        LDX st_toff
        LDA st_w
        CMP tile_n,X
        BNE .x
        LDA tile_nh,X
        ORA #$C0
        CMP st_w+1
.x:     RTS

pairat:                         ; st_a = VRAM address of tile pair X
        LDA tile_lo,X
        STA st_a
        LDA tile_hi,X
        STA st_a+1
        RTS
bufstart:
        LDA #<tilebuf
        STA ZP_TP
        LDA #>tilebuf
        STA ZP_TP+1
        RTS
bufnext:                        ; ZP_TP += 64
        LDA ZP_TP
        CLC
        ADC #64
        STA ZP_TP
        BCC .x
        INC ZP_TP+1
.x:     RTS

pairsame:                       ; C clear when the 32 words at st_a equal ZP_TP's 64 bytes
        LDA st_a
        LDY st_a+1
        JSR vread
        LDY #0
.w:     LDA !$0002
        CMP (ZP_TP),Y
        BNE .no
        INY
        LDA !$0003
        CMP (ZP_TP),Y
        BNE .no
        INY
        CPY #64
        BNE .w
        CLC
        RTS
.no:    SEC
        RTS

check:                          ; st_bandok, st_storok
        STZ st_bandok
        STZ st_storok
        JSR bandours
        BNE .s
        INC st_bandok
.s:     JSR bufstart
        LDX st_toff
.p:     JSR pairat
        JSR pairsame
        BCS .x
        JSR bufnext
        INX
        INX
        CPX st_tend
        BNE .p
        INC st_storok
.x:     RTS

; Give the band back: storage first, top rows first (after a flip it is on screen), each
; word back to the blank only where it still holds our data; then the band if ours.
release:
        JSR bufstart
        LDX st_toff
.pair:  JSR pairat
        JSR pairsame
        BCS .fix
        LDA st_a
        LDY st_a+1
        JSR vwrite
        LDY #32
.bl:    LDA st_sblank
        STA !$0002
        LDA st_sblank+1
        STA !$0003
        DEY
        BNE .bl
        BRA .next
.fix:   STZ st_i
.fw:    LDA st_a
        LDY st_a+1
        JSR peek
        LDY st_i
        LDA st_w
        CMP (ZP_TP),Y
        BNE .keep
        INY
        LDA st_w+1
        CMP (ZP_TP),Y
        BNE .keep
        LDA st_a
        LDY st_a+1
        JSR vwrite
        LDA st_sblank
        STA !$0002
        LDA st_sblank+1
        STA !$0003
.keep:  INC st_a
        BNE .k
        INC st_a+1
.k:     LDA st_i
        CLC
        ADC #2
        STA st_i
        CMP #64
        BNE .fw
.next:  JSR bufnext
        INX
        INX
        CPX st_tend
        BNE .pair
        JSR bandours
        BNE .done
        LDX st_boff
        LDA #4
        STA st_r
        LDA #<savebuf
        STA ZP_TP
        LDA #>savebuf
        STA ZP_TP+1
.band:  LDA band_lo,X
        LDY band_hi,X
        JSR vwrite
        LDY #0
.bw:    LDA st_blank
        STA st_w
        LDA st_blank+1
        STA st_w+1
        LDA st_over
        BEQ .bput
        LDA (ZP_TP),Y           ; overlay: the scene's own entry
        STA st_w
        INY
        LDA (ZP_TP),Y
        STA st_w+1
        DEY
.bput:  LDA st_w
        STA !$0002
        LDA st_w+1
        STA !$0003
        INY
        INY
        CPY #2*NTILES
        BNE .bw
        LDA ZP_TP
        CLC
        ADC #2*NTILES
        STA ZP_TP
        BCC .bn
        INC ZP_TP+1
.bn:    INX
        DEC st_r
        BNE .band
.done:  STZ st_shown
        RTS

; C clear when the band holds the entry of BAT row 23 (any entries in overlay mode), the
; storage is free (that entry too, or zero VRAM tiles no entry on screen points at) and
; no entry on screen uses palettes 12-15. st_q, st_k and batscan's results are set.
claim:
        LDX st_q
        LDA sent_lo,X
        LDY sent_hi,X
        JSR peek
        LDA st_w
        STA st_blank
        STA st_sblank
        LDA st_w+1
        STA st_blank+1
        STA st_sblank+1
        LDA st_over
        BEQ .blank
        JSR bandsame            ; overlay: the band as it was at the last failed round
        BCC .stor
        RTS
.blank: LDX st_boff
        LDA #4
        STA st_r
.band:  LDA band_lo,X
        LDY band_hi,X
        JSR vread
        LDY #NTILES
.bw:    LDA !$0002
        CMP st_blank
        BNE .busy
        LDA !$0003
        CMP st_blank+1
        BNE .busy
        DEY
        BNE .bw
        INX
        DEC st_r
        BNE .band
.stor:  LDA st_k
        CMP #4
        BCC .bat
        STZ st_sblank
        STZ st_sblank+1
.bat:   LDX st_toff
.pair:  JSR pairat
        LDA st_a
        LDY st_a+1
        JSR vread
        LDY #32
.pw:    LDA !$0002
        CMP st_sblank
        BNE .busy
        LDA !$0003
        CMP st_sblank+1
        BNE .busy
        DEY
        BNE .pw
        INX
        INX
        CPX st_tend
        BNE .pair
        LDA st_pal
        BNE .busy
        LDA st_k
        CMP #4
        BCC .ok
        BEQ .a
        LDA st_refb
        BNE .busy
        BRA .ok
.a:     LDA st_refa
        BNE .busy
.ok:    CLC
        RTS
.busy:  SEC
        RTS

batscan:                        ; the 32 x 32 entries on screen: st_pal set when one uses
        STZ st_pal              ; palettes 12-15, st_refa / st_refb when one points at a
        STZ st_refa             ; VTA / VTB storage tile
        STZ st_refb
        LDA st_q                ; first entry: (q & 2) * 1024 + (q & 1) * 32
        AND #1
        BEQ .x0
        LDA #32
.x0:    STA st_a
        LDA st_q
        AND #2
        ASL A
        ASL A
        STA st_a+1
        LDA #32
        STA st_r
.row:   LDA st_a
        LDY st_a+1
        JSR vread
        LDX #32
.w:     LDA !$0002
        STA st_w
        LDA !$0003
        CMP #$C0
        BCS .pal
        AND #$0F
        CMP #>VTA
        BNE .b
        LDA st_w
        SEC
        SBC #<VTA
        CMP #NTILES
        BCS .n
        STX st_refa
        BRA .n
.b:     CMP #>VTB
        BNE .n
        LDA st_w
        SEC
        SBC #<VTB
        CMP #NTILES
        BCS .n
        STX st_refb
        BRA .n
.pal:   STX st_pal
.n:     DEX
        BNE .w
        LDA st_a                ; next row: 64 entries on
        CLC
        ADC #64
        STA st_a
        BCC .r
        INC st_a+1
.r:     DEC st_r
        BNE .row
        RTS

saveband:                       ; the 4 band rows of st_boff to savebuf
        LDX st_boff
        LDA #<savebuf
        STA .tai+3
        LDA #>savebuf
        STA .tai+4
.row:   LDA band_lo,X
        LDY band_hi,X
        JSR vread
.tai:   TAI !$0002,savebuf,2*NTILES
        LDA .tai+3
        CLC
        ADC #2*NTILES
        STA .tai+3
        BCC .n
        INC .tai+4
.n:     INX
        TXA
        SEC
        SBC st_boff
        CMP #4
        BNE .row
        RTS

bandsame:                       ; C clear when the 4 band rows of st_boff equal savebuf
        LDA #<savebuf
        STA ZP_TP
        LDA #>savebuf
        STA ZP_TP+1
        LDX st_boff
        LDA #4
        STA st_r
.row:   LDA band_lo,X
        LDY band_hi,X
        JSR vread
        LDY #0
.w:     LDA !$0002
        CMP (ZP_TP),Y
        BNE .no
        INY
        LDA !$0003
        CMP (ZP_TP),Y
        BNE .no
        INY
        CPY #2*NTILES
        BNE .w
        LDA ZP_TP
        CLC
        ADC #2*NTILES
        STA ZP_TP
        BCC .n
        INC ZP_TP+1
.n:     INX
        DEC st_r
        BNE .row
        CLC
        RTS
.no:    SEC
        RTS

palettes:                       ; BG palettes 12-15: colour i white when bit k of i is set
        LDA #$C0
        STA !$0402
        STZ !$0403
        LDX #0
.p:     TXA
        LSR A
        LSR A
        LSR A
        LSR A
        TAY
        TXA
        AND #$0F
        AND bitmask,Y
        BEQ .blk
        LDA #$FF
        STA !$0404
        LDA #$01
        STA !$0405
        BRA .n
.blk:   STZ !$0404
        STZ !$0405
.n:     INX
        CPX #64
        BNE .p
        RTS
bitmask: .db 1,2,4,8

palok:                          ; Z set when palette 12 colour 1 is still white
        LDA #$C1
        STA !$0402
        STZ !$0403
        LDA !$0404
        CMP #$FF
        BNE .x
        LDA !$0405
        AND #$01
        CMP #$01
.x:     RTS

uptiles:                        ; tilebuf to the 15 storage tile pairs
        LDA #<tilebuf
        STA .tia+1
        LDA #>tilebuf
        STA .tia+2
        LDX st_toff
.pair:  LDA tile_lo,X
        LDY tile_hi,X
        JSR vwrite
.tia:   TIA tilebuf,!$0002,64
        LDA .tia+1
        CLC
        ADC #64
        STA .tia+1
        BCC .n
        INC .tia+2
.n:     INX
        INX
        CPX st_tend
        BNE .pair
        RTS

upload:                         ; palettes, tiles, then the 4 band rows (palette 12+row)
        JSR palettes
        JSR uptiles
        LDX st_boff
        STZ st_r
.row:   LDA band_lo,X
        LDY band_hi,X
        JSR vwrite
        LDY st_r
        LDA bandpal,Y
        STA st_p
        LDY st_toff
.cell:  LDA tile_n,Y
        STA !$0002
        LDA tile_nh,Y
        ORA st_p
        STA !$0003
        INY
        CPY st_tend
        BNE .cell
        INX
        INC st_r
        LDA st_r
        CMP #4
        BNE .row
        RTS
bandpal: .db $C0,$D0,$E0,$F0

; --- render the cue payload at st_rend ---------------------------------------------------
; Payload: first line (0 top, 1 bottom), then per line: x, glyph codes (2+), 01 = next
; line, 00 = end. Column c of line L is +c*32 + L*16: 8 words of planes 0-1 (L=0) or 2-3
; (L=1), glyph rows at pixel rows 2-13 of the 16-pixel line. Drawn into RENDERBUF at most
; RGLYPHS glyphs per call; tilebuf (what check compares VRAM with) gets it in one copy.
render:                         ; payload st_pnext; C set when done
        LDA st_rgo
        BNE .cont
        STZ RENDERBUF
        TII RENDERBUF,RENDERBUF+1,NTILES*32-1
        LDA st_pnext
        STA ZP_TP
        LDA st_pnext+1
        STA ZP_TP+1
        JSR .get
        STA st_line
        JSR .get
        STA st_x
        INC st_rgo
        BRA .go
.cont:  LDA st_rpos
        STA ZP_TP
        LDA st_rpos+1
        STA ZP_TP+1
.go:    LDA #RGLYPHS
        STA st_gn
.gl:    JSR .get
        CMP #2
        BCC .ctl
        SBC #2
        JSR glyph
        DEC st_gn
        BNE .gl
        LDA ZP_TP
        STA st_rpos
        LDA ZP_TP+1
        STA st_rpos+1
        CLC
        RTS
.ctl:   CMP #1
        BNE .end
        INC st_line
        JSR .get
        STA st_x
        BRA .gl
.end:   STZ st_rgo
        SEC
        RTS
.get:   LDA (ZP_TP)
        INC ZP_TP
        BNE .g
        INC ZP_TP+1
.g:     RTS

glyph:                          ; A = glyph index, drawn at st_x on st_line
        TAX
        LDA FONT_LO,X
        STA ZP_GP
        LDA FONT_HI,X
        STA ZP_GP+1
        LDA FONT_W,X
        PHA
        LDA st_x
        AND #7
        STA st_sh
        LDA st_line
        ASL A
        ASL A
        ASL A
        ASL A
        STA ZP_T
        LDA st_x                ; column
        LSR A
        LSR A
        LSR A
        PHA
        LSR A
        LSR A
        LSR A
        STA ZP_BP+1
        PLA
        AND #7
        ASL A
        ASL A
        ASL A
        ASL A
        ASL A
        ORA ZP_T
        CLC
        ADC #<RENDERBUF
        STA ZP_BP
        LDA ZP_BP+1
        ADC #>RENDERBUF
        STA ZP_BP+1
        LDA ZP_BP
        CLC
        ADC #32
        STA ZP_BP2
        LDA ZP_BP+1
        ADC #0
        STA ZP_BP2+1
        LDX #0
.row:   TXA
        TAY
        LDA (ZP_GP),Y
        STA ZP_T
        STZ ZP_T+1
        LDY st_sh
        BEQ .put
.sh:    LSR ZP_T
        ROR ZP_T+1
        DEY
        BNE .sh
.put:   LDY rowoff,X
        LDA (ZP_BP),Y
        ORA ZP_T
        STA (ZP_BP),Y
        LDA (ZP_BP2),Y
        ORA ZP_T+1
        STA (ZP_BP2),Y
        INX
        CPX #12
        BNE .row
        PLA
        CLC
        ADC st_x
        STA st_x
        RTS
rowoff: .db 4,6,8,10,12,14,1,3,5,7,9,11

; --- variables (zero on disc) -------------------------------------------------------------
st_state: .db 0                 ; 0 off, 1 loading, 2 armed, 3 running
st_idle:  .db 0
st_want:  .db 0                 ; a cue should be on screen
st_shown: .db 0                 ; the band is ours and shows it
st_lost:  .db 0                 ; the scene took the band; waiting st_retry frames
st_dirty: .db 0                 ; tilebuf newer than VRAM
st_quiet: .db 0
st_line:  .db 0
st_x:     .db 0
st_sh:    .db 0
st_ptr:   .dw 0
st_rend:  .dw 0                 ; payload to render (high byte 0: none)
st_end:   .dw 0
st_clock: .dw 0
st_wait:  .dw 0
st_w:     .dw 0
st_blank: .dw 0
st_seen:  .db 0                 ; the voice was seen playing
st_q:     .db 0                 ; BAT quadrant with the band
st_over:  .db 0                 ; $80: the band covers the scene (overlay)
st_retry: .db 0
st_losses: .db 0                ; band losses in this cue
st_pal:   .db 0                 ; batscan results
st_refa:  .db 0
st_refb:  .db 0
st_k:     .db 0                 ; storage set (see setmode)
st_sblank: .dw 0                ; storage's free value: BAT blank entry or 0
st_toff:  .db 0                 ; tile table offset for st_k, and its end
st_tend:  .db 0
st_boff:  .db 0                 ; band table offset for st_q
st_bandok: .db 0
st_storok: .db 0
st_a:     .dw 0
st_i:     .db 0
st_r:     .db 0
st_p:     .db 0
st_n:     .db 0                 ; claim tries left this frame
st_scan:  .db 0                 ; batscan ran this frame (st_q, st_pal, st_refa/b set)
st_scanok: .db 0                ; ... in the previous idle frame
st_rgo:   .db 0                 ; a render is under way
st_pnext: .dw 0                 ; payload being drawn in RENDERBUF
st_pdone: .db 0                 ; ... and it is complete
st_heavy: .db 0                 ; this frame's sync did a heavy step
st_line0: .db 0                 ; first line of the cue on screen
st_t:     .db 0
st_rpos:  .dw 0                 ; its next payload byte
st_gn:    .db 0                 ; glyphs left this call
st_args:  .ds 8
zsave:    .ds 10
tilebuf:  .ds NTILES*32
savebuf:  .ds 4*NTILES*2        ; the scene's band entries in overlay mode
