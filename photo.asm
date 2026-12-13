;=============================================================================
; KARÁCSONYI CSENDÉLET – valósághű kép Videoton TVC 64K-ra, 16 színű mód (128x240)
; Sugárkövetéssel renderelt jelenet, hibaszórásos ditheringgel a TVC palettájára.
; Közben szól a Csendes éj. Esc: kilépés a BASIC-be. Indítás: 10 PRINT USR(6659)
;=============================================================================
        DEVICE NOSLOT64K

VRAM        equ $8000
P_SAVE      equ $0003
PORT03      equ $0B11
PORT05      equ $0B12
PORT06      equ $0B13
INKV        equ $0B4D
PAPERV      equ $0B4E
BORDERV     equ $0B4F
MAP_DEMO    equ $90
K_ESC       equ $08

        ORG $19EF
        db $0F,$0A,$00,$DD
        db " USR"
        db $96
        db "6659"
        db $95,$FF
        db 0,0,0,0,0
        ASSERT $ == 6659

start:
        di
        ld (quit_sp+1),sp
        ld a,MAP_DEMO
        ld (P_SAVE),a
        out ($02),a
        ld sp,0
        xor a
        out ($05),a
        out ($03),a
        out ($00),a
        ld a,2
        out ($06),a
        ld hl,BSS
        ld de,BSS+1
        ld bc,BSS_LEN-1
        ld (hl),0
        ldir
        call cls_all
        ld hl,IMG_PHOTO
        ld de,VRAM
        ld bc,240*64
        call unlz
        ld hl,MUS_SILENT
        call play_music
.loop:  call vsync
        call snd_tick
        call read_keys
        ld a,(knew+1)
        and K_ESC
        jr z,.loop
        jp quit

cls_all:
        ld hl,VRAM
        ld de,VRAM+1
        ld bc,$4000-1
        ld (hl),0
        ldir
        ret

; unlz: HL = forrás, DE = cél, BC = kibontott hossz
unlz:
        ld (ur_left),bc
.loop:  ld bc,(ur_left)
        ld a,b
        or c
        ret z
        ld a,(hl)
        inc hl
        bit 7,a
        jr nz,.match
        inc a
        ld c,a
        ld b,0
        call .dec
        ldir
        jr .loop
.match: ld c,a                  ; token
        and 7
        ld b,a
        ld a,c
        ld c,(hl)               ; BC = távolság-1
        inc hl
        rrca
        rrca
        rrca
        and 15
        cp 15
        jr nz,.short
        ld a,(hl)
        inc hl
        push hl
        push bc
        ld l,a
        ld h,0
        ld bc,18
        add hl,bc
        pop bc
        jr .go
.short: add a,3
        push hl
        ld l,a
        ld h,0
.go:    push hl                 ; hossz
        ld h,d
        ld l,e
        scf
        sbc hl,bc               ; HL = DE - távolság
        pop bc
        call .dec
        ldir
        pop hl
        jr .loop
.dec:   push hl
        ld hl,(ur_left)
        or a
        sbc hl,bc
        ld (ur_left),hl
        pop hl
        ret

vsync:
        ld hl,3000
.w:     in a,($59)
        and $10
        jr z,.got
        dec hl
        ld a,h
        or l
        jr nz,.w
.got:   out ($07),a
        ret

read_keys:
        ld hl,(keys)
        ld (kprev),hl
        ld de,0
        ld a,8 : out ($03),a : in a,($58) : cpl
        bit 3,a : jr z,$+4 : set 2,d
        ld a,7 : out ($03),a : in a,($58) : cpl
        ld c,a
        bit 3,c : jr z,$+4 : set 3,d
        bit 5,c : jr z,$+4 : set 2,d
        ld (keys),de
        ld hl,(kprev)
        ld a,l : cpl : and e : ld (knew),a
        ld a,h : cpl : and d : ld (knew+1),a
        ret

quit:
        call snd_stop
.rel:   call vsync
        call read_keys
        ld hl,(keys)
        ld a,h
        or l
        jr nz,.rel
        call cls_all
        ld a,$70
        ld (P_SAVE),a
        out ($02),a
        ld a,(PORT06) : out ($06),a
        ld a,(PORT05) : out ($05),a
        ld a,(PORT03) : out ($03),a
        ld a,(BORDERV) : out ($00),a
        ld a,(PAPERV) : and 3 : add a,$60 : ld c,a
        xor a
        out (c),a
        ld a,(INKV) : and 3 : add a,$60 : ld c,a
        ld a,$55
        out (c),a
        out ($07),a
quit_sp:
        ld sp,0
        ei
        rst $30
        db $05
        ret

; HANG: hangjegyenként (képkocka, hangmagasság alsó, felső 4 bit | burkoló<<4), 0 a vége
play_music:
        ld (snd_ptr),hl
        ld (snd_loop),hl
        jr snd_next
play_once:
        ld (snd_ptr),hl
        ld hl,0
        ld (snd_loop),hl
        jr snd_next

snd_tick:
        ld a,(snd_ptr+1)
        or a
        ret z
        ld hl,snd_cnt
        dec (hl)
        jr z,snd_next
        ld a,(snd_rest)
        or a
        ret nz
        ld a,(hl)
        dec a
        jr nz,.env
        ld a,(snd_gap)
        or a
        jr z,.env
        ld a,2                  ; a hangjegy utolsó képkockája: csend
        out ($06),a
        ret
.env:   ld hl,snd_k
        ld a,(hl)
        cp 15
        jr z,.k
        inc a
        ld (hl),a
.k:     ld hl,(snd_env)
        add a,l
        ld l,a
        jr nc,$+3
        inc h
        ld a,(hl)
        add a,a
        add a,a
        or 2
        out ($06),a
        ret

snd_next:
        ld hl,(snd_ptr)
        ld a,(hl)
        or a
        jr nz,.go
        ld hl,(snd_loop)
        ld a,h
        or l
        jr z,snd_stop
        ld a,(hl)
.go:    ld (snd_cnt),a
        cp 4
        ld a,0
        jr c,$+3
        inc a
        ld (snd_gap),a
        inc hl
        ld a,(hl)
        out ($04),a
        inc hl
        ld a,(hl)
        inc hl
        ld (snd_ptr),hl
        ld c,a
        and $F0
        cp $F0
        jr z,.rest
        ld l,a
        ld h,0
        ld de,ENVTAB
        add hl,de
        ld (snd_env),hl
        ld a,c
        and $0F
        or $10
        out ($05),a
        xor a
        ld (snd_k),a
        ld (snd_rest),a
        ld a,(hl)
        add a,a
        add a,a
        or 2
        out ($06),a
        ret
.rest:  ld a,1
        ld (snd_rest),a
        ld a,2
        out ($06),a
        ret

snd_stop:
        xor a
        out ($05),a
        ld a,2
        out ($06),a
        ld hl,0
        ld (snd_ptr),hl
        ret


        include "photo_data.inc"
        include "music.inc"
CODE_END:
        ASSERT CODE_END <= $8000

        ORG $F800
BSS:
ur_left:    dw 0
keys:       dw 0
kprev:      dw 0
knew:       dw 0
snd_ptr:    dw 0
snd_loop:   dw 0
snd_cnt:    db 0
snd_gap:    db 0
snd_rest:   db 0
snd_k:      db 0
snd_env:    dw 0
BSS_LEN     equ $-BSS

        SAVEBIN "photo.bin",$19EF,CODE_END-$19EF
