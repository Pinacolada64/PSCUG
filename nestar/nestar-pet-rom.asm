; Nestar Systems Cluster/One network ROM for the Commodore PET, $9000-$9FFF
;
; Commented disassembly. "make" builds it with 64tass and checks that the
; result is identical to "pet 9000-9fff.rom".
;
; This ROM is for BASIC 2.0 (the "upgrade" ROMs). It uses BASIC 2.0 addresses,
; so its "@" commands cannot work with BASIC 4.0.
;
; The PET is a "Drone". The file server is the "Queen". The Queen polls each
; Drone in turn, and a Drone only talks when it is polled.
;
; How an "@" command works:
;   1. wedge_main sees "@" at the start of a BASIC statement.
;   2. at_command sends a hello message, then the text of the command.
;   3. wait_for_queen waits. The interrupt handler does all the talking.
;   4. The Queen sends messages that store data in memory or print text.
;   5. The Queen changes resume_ptr, and the PET continues from there.
;
; Message types:   from the Queen            from the Drone
;                  0  no more messages       0  no more messages
;                  4  store in memory        3  hello
;                  5  store in zero page     7  command text
;                  6  print                  8  contents of memory
;
; Names in lower case were made up for this disassembly, except the BASIC and
; KERNAL names. The original source code has not been found.

; BASIC and KERNAL routines in the PET's own ROM (BASIC 2.0 addresses)
rdymsg          = $c389  ; print "READY." and wait for a command
newstt          = $c6f7  ; BASIC's statement loop: fetch a character and run it
synerr          = $ce03  ; print ?SYNTAX ERROR
irq_normal      = $e62e  ; the PET's normal interrupt handler
irq_exit        = $e6e4  ; restore Y, X, A and return from interrupt
stop_key        = $f301  ; check the STOP key; Z=1 if it is pressed
chrout          = $ffd2  ; print the character in A

; Zero page
prgptr          = $28    ; pointer to the start of the BASIC program
varptr          = $2a    ; pointer to the start of BASIC variables (= program end)
memsiz          = $34    ; pointer to the top of BASIC memory
chrget          = $70    ; BASIC's routine to fetch the next character
chrgot          = $76    ; same, but fetch the current character again
txtptr          = $77    ; pointer into the BASIC text, inside chrget
wedge           = $79    ; part of chrget that this ROM replaces
inline_ptr      = $7a    ; borrowed by set_ports, then put back
save_char       = $7c    ; character that chrget just fetched
upload_ptr      = $80    ; next byte of memory to send to the Queen
upload_count    = $82    ; minus the number of bytes left to send
store_ptr       = $84    ; where data from the Queen is stored
resume_ptr      = $86    ; where to go when a command is finished
irqvec          = $90    ; interrupt vector
stop_flag       = $9b    ; keyboard row holding the STOP key
key_count       = $9e    ; number of keys waiting in the keyboard buffer
bufptr          = $d6    ; pointer to the current message buffer

; Work area in the cassette buffers
keybuf          = $026f  ; keyboard buffer
options         = $027a  ; bit 7: STOP key off, bit 6: force reset, bit 5: POKE off
saved_sp        = $027b  ; stack pointer during a conversation, 0 = no conversation
timer           = $027d  ; interrupts since the Queen was last heard from
printing        = $027e  ; not 0 while text from the Queen is being printed
rx_type         = $027f  ; type of the message being received
sent_count      = $0280  ; number of messages sent in this pass
crc_hi          = $0281  ; checksum, high byte
crc_lo          = $0282  ; checksum, low byte
rx_len          = $0285  ; length byte of the message being received (data + 2)
tx_len          = $0286  ; length byte of the message being sent (data + 2)
cmd_buf         = $0287  ; command message: +0 sent flag, +1 type, +2 length
cmd_data        = $028a  ; command message: data
rx_buf          = $02ca  ; received message: +0 busy flag, +1 type, +2 length
rx_data         = $02cd  ; received message: data
up_buf          = $030d  ; upload message: +0 sent flag, +1 type, +2 length
up_data         = $0310  ; upload message: data

; Hardware
io              = $e800  ; start of the I/O chips
bus_in          = $e820  ; PIA 2 port A: 8 data lines from the bus
bus_in_ctl      = $e821  ; PIA 2: bit 7 = clock seen, output CA2 = our acknowledge
bus_out         = $e822  ; PIA 2 port B: 8 data lines to the bus
bus_out_ctl     = $e823  ; PIA 2 control register for port B
select          = $e840  ; VIA port B: bits 7 and 6 both 0 = the Queen selected us

        * = $9000

; Checksum tables, used by update_crc. Together, crc_hi_table[i] and
; crc_lo_table[i] are the 16-bit CRC of the byte i, with polynomial $800A.
crc_hi_table
        .byte $00, $80, $80, $00, $80, $00, $00, $80, $80, $00, $00, $80, $00, $80, $80, $00
        .byte $80, $00, $00, $80, $00, $80, $80, $00, $00, $80, $80, $00, $80, $00, $00, $80
        .byte $81, $01, $01, $81, $01, $81, $81, $01, $01, $81, $81, $01, $81, $01, $01, $81
        .byte $01, $81, $81, $01, $81, $01, $01, $81, $81, $01, $01, $81, $01, $81, $81, $01
        .byte $83, $03, $03, $83, $03, $83, $83, $03, $03, $83, $83, $03, $83, $03, $03, $83
        .byte $03, $83, $83, $03, $83, $03, $03, $83, $83, $03, $03, $83, $03, $83, $83, $03
        .byte $02, $82, $82, $02, $82, $02, $02, $82, $82, $02, $02, $82, $02, $82, $82, $02
        .byte $82, $02, $02, $82, $02, $82, $82, $02, $02, $82, $82, $02, $82, $02, $02, $82
        .byte $86, $06, $06, $86, $06, $86, $86, $06, $06, $86, $86, $06, $86, $06, $06, $86
        .byte $06, $86, $86, $06, $86, $06, $06, $86, $86, $06, $06, $86, $06, $86, $86, $06
        .byte $07, $87, $87, $07, $87, $07, $07, $87, $87, $07, $07, $87, $07, $87, $87, $07
        .byte $87, $07, $07, $87, $07, $87, $87, $07, $07, $87, $87, $07, $87, $07, $07, $87
        .byte $05, $85, $85, $05, $85, $05, $05, $85, $85, $05, $05, $85, $05, $85, $85, $05
        .byte $85, $05, $05, $85, $05, $85, $85, $05, $05, $85, $85, $05, $85, $05, $05, $85
        .byte $84, $04, $04, $84, $04, $84, $84, $04, $04, $84, $84, $04, $84, $04, $04, $84
        .byte $04, $84, $84, $04, $84, $04, $04, $84, $84, $04, $04, $84, $04, $84, $84, $04

crc_lo_table
        .byte $00, $0a, $1e, $14, $36, $3c, $28, $22, $66, $6c, $78, $72, $50, $5a, $4e, $44
        .byte $c6, $cc, $d8, $d2, $f0, $fa, $ee, $e4, $a0, $aa, $be, $b4, $96, $9c, $88, $82
        .byte $86, $8c, $98, $92, $b0, $ba, $ae, $a4, $e0, $ea, $fe, $f4, $d6, $dc, $c8, $c2
        .byte $40, $4a, $5e, $54, $76, $7c, $68, $62, $26, $2c, $38, $32, $10, $1a, $0e, $04
        .byte $06, $0c, $18, $12, $30, $3a, $2e, $24, $60, $6a, $7e, $74, $56, $5c, $48, $42
        .byte $c0, $ca, $de, $d4, $f6, $fc, $e8, $e2, $a6, $ac, $b8, $b2, $90, $9a, $8e, $84
        .byte $80, $8a, $9e, $94, $b6, $bc, $a8, $a2, $e6, $ec, $f8, $f2, $d0, $da, $ce, $c4
        .byte $46, $4c, $58, $52, $70, $7a, $6e, $64, $20, $2a, $3e, $34, $16, $1c, $08, $02
        .byte $06, $0c, $18, $12, $30, $3a, $2e, $24, $60, $6a, $7e, $74, $56, $5c, $48, $42
        .byte $c0, $ca, $de, $d4, $f6, $fc, $e8, $e2, $a6, $ac, $b8, $b2, $90, $9a, $8e, $84
        .byte $80, $8a, $9e, $94, $b6, $bc, $a8, $a2, $e6, $ec, $f8, $f2, $d0, $da, $ce, $c4
        .byte $46, $4c, $58, $52, $70, $7a, $6e, $64, $20, $2a, $3e, $34, $16, $1c, $08, $02
        .byte $00, $0a, $1e, $14, $36, $3c, $28, $22, $66, $6c, $78, $72, $50, $5a, $4e, $44
        .byte $c6, $cc, $d8, $d2, $f0, $fa, $ee, $e4, $a0, $aa, $be, $b4, $96, $9c, $88, $82
        .byte $86, $8c, $98, $92, $b0, $ba, $ae, $a4, $e0, $ea, $fe, $f4, $d6, $dc, $c8, $c2
        .byte $40, $4a, $5e, $54, $76, $7c, $68, $62, $26, $2c, $38, $32, $10, $1a, $0e, $04


; ----------------------------------------------------------------------
; start: SYS 37376 ($9200)
; Hook into BASIC, then print the banner. The network itself stays off until
; the first "@" command is typed.
start
        jsr install_wedge
        ldy #$00                        ; print the banner
print_banner
        lda banner,y
        bne print_banner_char
        rts
print_banner_char
        jsr chrout
        iny
        bne print_banner
banner
        .text "NESTAR SYSTEMS CLUSTER/ONE (TM)", 0
copyright
        .text "COPYRIGHT 1979 NESTAR SYSTEMS INC"

; ----------------------------------------------------------------------
; Address of the first unused byte after the program.
rom_end_ptr
        .word rom_end

; ----------------------------------------------------------------------
; Template for the "hello" message. send_hello copies it to cmd_buf+1.
; It tells the Queen where things are in this kind of computer, so the Queen
; does not need to know that it is talking to a PET. The Queen finishes a
; command by writing one of these addresses into resume_ptr.
hello
        .byte 3                         ; message type
        .byte 17                        ; number of data bytes that follow
        .word run_program               ; +0  go here to run the program
        .word rdymsg                    ; +2  go here to print READY
        .word synerr                    ; +4  go here for ?SYNTAX ERROR
        .word network_off               ; +6  go here to turn the network off
        .word $2000                     ; +8  top of memory (filled in later)
        .word varptr                    ; +10 where the end-of-program pointer is
        .word prgptr                    ; +12 program start - 1 (filled in later)
        .word resume_basic              ; +14 go here to continue the BASIC program
        .byte $b0                       ; +16 file type for a PET BASIC program

; ----------------------------------------------------------------------
; send_hello: fill in the hello message and send it (type 3).
; The loop copies 20 bytes, one more than the template needs, so the first byte
; of this routine ($A0) is copied too. It is not sent.
send_hello
        ldy #$13
copy_hello
        tax                             ; X = the byte copied last time
        lda hello,y
        sta cmd_buf+1,y
        dey
        bpl copy_hello
        txa                             ; A = $11, the template length byte
        ldx prgptr+1                    ; program start...
        ldy prgptr
        bne store_start                 ; ...minus 1
        dex
store_start
        dey
        stx cmd_data+13
        sty cmd_data+12
        ldx memsiz                      ; top of memory
        ldy memsiz+1
        stx cmd_data+8
        sty cmd_data+9
        tax                             ; X = 17 data bytes

; ----------------------------------------------------------------------
; send_command: send cmd_buf. In: X = number of data bytes.
; Only clears the "sent" flag, then waits. The interrupt handler does the real
; sending the next time the Queen polls us. After the hello message, the
; message type is always 7 (command text). Returns X = 0 and keeps A.
send_command
        stx cmd_buf+2
        ldx #$00                        ; 0 = please send this
        stx cmd_buf
wait_sent
        ldy cmd_buf                     ; the interrupt handler sets it to 1
        beq wait_sent
        ldy #$07                        ; type of the next message
        sty cmd_buf+1
        rts

; ----------------------------------------------------------------------
; run_program: the Queen sends us here after @RUN.
; Point BASIC at the tokenized text ":RUN" below and let it run that.
run_program
        lda #<run_text                  ; BASIC text pointer = run_text
        sta txtptr
        lda #>run_text
        sta txtptr+1
        ldx #$fe                        ; empty the stack
        txs
        jmp newstt
run_text
        .byte 0, $8a, 0, 0, 0           ; end of line, token for RUN, end of program

; ----------------------------------------------------------------------
; check_poke: BASIC is about to run POKE. The Queen can forbid it by setting
; bit 5 of options.
check_poke
        lda #$20
        and options
        beq wedge_normal
syntax_error
        jmp synerr

; ----------------------------------------------------------------------
; check_token: BASIC is starting a statement. A = its first byte.
; Block the commands that would disturb the network: OPEN always, and LOAD,
; SAVE and VERIFY while the network is on.
check_token
        cmp #$93                        ; token for LOAD
        bcc wedge_normal
        cmp #$9f                        ; token for OPEN
        beq syntax_error
        cmp #$97                        ; token for POKE
        beq check_poke
        cmp #$96                        ; token after VERIFY
        bcs wedge_normal
        lda irqvec+1                    ; is the network on?
        cmp #>irq_network
        beq syntax_error
        bne wedge_normal

; ----------------------------------------------------------------------
; wedge_code: 8 bytes copied over chrget, at $79-$80.
; BASIC calls chrget for every character, so this lets us see each one first.
; The NOP's address ($7C) is then reused as the variable save_char.
; The code below is only 7 bytes. The 8th byte copied is the first byte of
; wedge_main, which lands harmlessly on $80.
wedge_code
        jmp wedge_main                  ; goes to $79
        nop                             ; $7C, becomes save_char
        jmp wedge_space                 ; goes to $7D

; ----------------------------------------------------------------------
; wedge_main: every character BASIC fetches comes through here.
; Look at the return address on the stack. If its low byte is $F9, BASIC's
; statement loop at $C6F7 called us, so A is the start of a statement.
; Otherwise finish what the original chrget would have done.
wedge_main
        sta save_char
        pla                             ; peek at the return address
        pha
        cmp #$f9
        beq check_at
wedge_normal
        lda save_char
        cmp #':'                        ; ":" or higher: not a digit
        bcs wedge_done
wedge_space
        cmp #' '                        ; skip spaces
        bne wedge_digit
        jmp chrget
wedge_digit
        sec                             ; set carry as BASIC expects: clear for a digit
        sbc #$30
        sec
        sbc #$d0
wedge_done
        rts

; ----------------------------------------------------------------------
; check_at: start of a statement. Is it one of our "@" commands?
check_at
        lda save_char
        cmp #'@'
        bne check_token
        tya                             ; resume_basic takes these back
        pha
        txa
        pha
        lda irqvec+1                    ; network already on?
        cmp #>irq_network
        beq at_command
        jsr network_on

; ----------------------------------------------------------------------
; at_command: send the rest of the statement to the Queen.
; The ROM does not understand the commands itself. It sends the text as BASIC
; stored it, so LOAD, SAVE and RUN arrive as one-byte tokens ($93, $94, $8A).
; The text ends with $00 or ":", which is sent too. If it is longer than 63
; bytes, it goes in several messages.
at_command
        lda #<wait_for_queen            ; until the Queen changes it, wait
        sta resume_ptr
        lda #>wait_for_queen
        sta resume_ptr+1
        lda #$60                        ; RTS: make chrget return the raw character
        sta wedge
        jsr send_hello
copy_command
        jsr chrget                      ; next character of the command
        cpx #$3f                        ; buffer full?
        bne copy_store
        jsr send_command
copy_store
        sta cmd_data,x
        inx
        tay                             ; end of line?
        beq command_done
        cmp #':'                        ; end of statement?
        bne copy_command
command_done
        jsr send_command
        lda #$4c                        ; JMP: turn the wedge back on
        sta wedge

; ----------------------------------------------------------------------
; wait_for_queen: loop here until the Queen changes resume_ptr, or STOP is pressed.
wait_for_queen
        jsr stop_key
        beq command_stopped
        jmp (resume_ptr)
command_stopped
        jmp network_off

; ----------------------------------------------------------------------
; fill_upload: send memory to the Queen (used by @SAVE).
; The Queen starts this by setting upload_ptr and upload_count with a type 5
; message. Memory goes out in type 8 messages of up to 63 bytes.
; Entered from send_pending with X = 0 and Y = 0.
fill_upload
        lda upload_count                ; anything left to send?
        ora upload_count+1
        beq send_upload
        lda (upload_ptr,x)
        sta up_data,y
        iny
        inc upload_ptr
        bne fill_count
        inc upload_ptr+1
fill_count
        inc upload_count
        bne fill_next
        inc upload_count+1
fill_next
        cpy #$3f                        ; 63 bytes is a full message
        bne fill_upload
send_upload
        tya                             ; did we collect any?
        beq send_command_buf
        stx up_buf
        sty up_buf+2
        ldy #<up_buf
        ldx #>up_buf
        jsr send_message

; ----------------------------------------------------------------------
; send_pending: send any upload data, then cmd_buf if it is waiting.
send_pending
        ldx #$00
        ldy #$00
        beq fill_upload
send_command_buf
        ldy #<cmd_buf
        ldx #>cmd_buf
        jmp send_message

; ----------------------------------------------------------------------
; network_off: used for @OFF and when STOP is pressed.
; Reset the bus port, restore the normal interrupt handler, then carry on with
; BASIC. The BASIC hook stays in place.
network_off
        sei
        lda #$04                        ; back to the PET's idle settings
        sta bus_in_ctl
        sta bus_out_ctl
        lda #$ff
        sta bus_out
        lda bus_in                      ; clear the "clock seen" bit
        lda #<irq_normal
        sta irqvec
        lda #>irq_normal
        sta irqvec+1
        cli

; ----------------------------------------------------------------------
; resume_basic: carry on with the BASIC program after an "@" command.
resume_basic
        pla
        tax
        pla
        tay
        jmp chrgot

; ----------------------------------------------------------------------
; install_wedge: hook into chrget and clear our variables.
install_wedge
        ldy #$08
copy_wedge
        lda wedge_code-1,y              ; Y counts 8 down to 1
        sta wedge-1,y
        dey
        bne copy_wedge
        cld
        tya                             ; A = 0
        sta crc_hi
        sta crc_lo
        sta options
        sta upload_count
        sta upload_count+1
        sta up_buf
        sta rx_buf
        lda #$01                        ; 1 = nothing to send
        sta cmd_buf
        lda #$08                        ; upload messages are type 8
        sta up_buf+1
handler_done
        rts

; ----------------------------------------------------------------------
; handle_message: act on a message from the Queen. In: A = type.
;   4 = store data in memory at store_ptr
;   5 = store data in zero page (first data byte = offset from $80)
;   6 = print data on the screen
; Anything else ends the conversation.
handle_message
        ldy #<rx_buf                    ; receive into rx_buf
        ldx #>rx_buf
        cmp #$06
        bne check_store
        jsr receive_data
        inc printing                    ; tell irq_network to send "busy"
        ldy #$00
print_loop
        cpy rx_buf+2
        beq print_done
        lda rx_data,y
        jsr chrout
        iny
        bne print_loop
print_done
        dec printing
        lda #$ff                        ; $FF = finished printing
        jsr send_byte
        rts
check_store
        cmp #$04
        bne check_zero_page
        jsr receive_data
        ldy #$00
        ldx #$00
store_loop
        cpy rx_buf+2
        beq handler_done
        lda rx_data,y
        iny
        sta (store_ptr,x)
        inc store_ptr
        bne store_loop
        inc store_ptr+1
        jmp store_loop

; ----------------------------------------------------------------------
; Type 5: the offset wraps around, so $80+offset reaches all of zero page.
; For example, offset $AA is $2A, BASIC's end-of-program pointer.
check_zero_page
        cmp #$05
        beq store_zero_page
        jmp end_conversation
store_zero_page
        jsr receive_data
        ldx rx_data                     ; offset from $80
        ldy #$01
zero_page_loop
        cpy rx_buf+2
        beq handler_done
        lda rx_data,y
        sta upload_ptr,x
        inx
        iny
        bne zero_page_loop

; ----------------------------------------------------------------------
; network_on: take over the interrupt and set up the bus port.
; The table after "jsr set_ports" lists: register, bits to keep, bits to set.
network_on
        jsr install_wedge
        sei
        lda #$00
        sta saved_sp                    ; no conversation
        sta printing
        lda #>irq_network
        sta irqvec+1
        lda #<irq_network
        sta irqvec
        jsr set_ports
        .byte $23, $c0, $38             ; bus_out_ctl: choose direction register
        .byte $22, $00, $ff             ; bus_out: all 8 lines are outputs
        .byte $23, $ff, $04             ; bus_out_ctl: choose data register
        .byte $22, $00, $ff             ; bus_out: let go of the data lines
        .byte $21, $c0, $3a             ; bus_in_ctl: choose direction register
        .byte $20, $00, $00             ; bus_in: all 8 lines are inputs
        .byte $21, $ff, $04             ; bus_in_ctl: choose data register
        .byte $42, $00, $1e             ; VIA port B direction: lines 1-4 are outputs
        .byte $40, $e1, $06             ; VIA port B: let go of two control lines
        .byte 0                         ; end of table
        cli
        rts

; ----------------------------------------------------------------------
; irq_network: runs 60 times a second while the network is on.
; There are three cases:
;   - Printing: send a 0 so the Queen knows we are still busy.
;   - In a conversation: count up, and give up after 4 ticks without progress.
;   - Idle: if the Queen has selected us, have a conversation.
irq_network
        lda printing
        beq check_timeout
        lda #$00
        sta printing
        cli                             ; allow the next interrupt
        sta timer                       ; restart the timeout
        jsr send_byte                   ; A = 0, "still busy"
        inc printing
        jmp irq_exit
check_timeout
        lda saved_sp
        beq check_selected
        lda bus_out                     ; clear any pending flag
        inc timer
        lda timer
        cmp #$04
        bcs end_conversation
go_normal_irq
        jmp normal_irq

; ----------------------------------------------------------------------
; check_selected: is the Queen polling us?
; US patent 4,253,087 describes how 15 stations share 8 select lines: each one
; is wired to one line from a group of 3 and one from a group of 5. The two bits
; tested here are probably those two lines.
; A conversation is: one byte that we ignore, the Queen's messages up to a type
; 0, then our messages up to a 0.
check_selected
        bit select                      ; both select lines low?
        bmi go_normal_irq
        bvs go_normal_irq
        sta timer
        lda bus_out
        tsx
        stx saved_sp
        jsr receive_byte                ; first byte is ignored
        jsr receive_all                 ; listen
        jsr send_all                    ; then talk

; ----------------------------------------------------------------------
; end_conversation: also the way out after a timeout. Putting back the saved
; stack pointer forgets everything that was being called.
end_conversation
        sei
        ldx saved_sp
        txs
        ldx #$00
        stx saved_sp
        dex                             ; $FF = let go of the data lines
        stx bus_out
        jmp irq_exit

; ----------------------------------------------------------------------
; receive_byte: wait for the Queen's clock, read a byte, acknowledge. Out: A.
; Reading bus_in clears the "clock seen" bit. $36 and $3E switch the
; acknowledge line low and then high again.
receive_byte
        bit bus_in_ctl
        bpl receive_byte
        sei
        lda #$36
        sta bus_in_ctl
        lda bus_in
        pha
        lda #$3e
        sta bus_in_ctl
        pla
        cli
        rts

; ----------------------------------------------------------------------
; send_byte_crc: add A to the checksum, then send it.
; send_byte: send A. This takes two clocks from the Queen: one to read the byte,
; and one after which we let go of the data lines.
send_byte_crc
        jsr update_crc
send_byte
        sta bus_out
send_wait_1
        bit bus_in_ctl
        bpl send_wait_1
        sei
        lda #$36
        sta bus_in_ctl
        lda bus_in
        pha
        lda #$3e
        sta bus_in_ctl
        pla
        cli
send_wait_2
        bit bus_in_ctl
        bpl send_wait_2
        lda #$ff
        sta bus_out
        sei
        lda #$36
        sta bus_in_ctl
        lda bus_in
        pha
        lda #$3e
        sta bus_in_ctl
        pla
        cli
        rts

; ----------------------------------------------------------------------
; receive_byte_crc: receive a byte and add it to the checksum.
; update_crc: add A to the checksum. Keeps A.
; This is a 16-bit CRC with polynomial $800A, using the tables at $9000.
receive_byte_crc
        jsr receive_byte
update_crc
        pha
        ldx crc_hi
        lda crc_lo
        eor crc_hi_table,x
        sta crc_hi
        pla
        pha
        eor crc_lo_table,x
        sta crc_lo
        pla
        rts

; ----------------------------------------------------------------------
; send_crc: finish the checksum, send it (high byte first), clear it, and
; receive the Queen's answer. Out: A = 0 if the Queen got it correctly.
send_crc
        lda #$00
        jsr update_crc                  ; two zero bytes finish the CRC
        jsr update_crc
        lda crc_hi
        jsr send_byte
        lda crc_lo
        jsr send_byte
        lda #$00
        sta crc_lo
        sta crc_hi
        jmp receive_byte

; ----------------------------------------------------------------------
; send_all: send every waiting message, then a 0 to say we are done.
send_all
        lda #$00
        sta sent_count
        jsr send_pending
        lda sent_count                  ; repeat until nothing was sent
        bne send_all
        jmp send_byte                   ; A = 0

; ----------------------------------------------------------------------
; send_message: send one message. In: Y/X = low/high address of its buffer.
; On the bus a message is:
;   type, length+2, checksum (2 bytes), then the Queen answers 0 for OK
;   data, LAST BYTE FIRST, checksum (2 bytes), then the Queen answers 0 for OK
; If the answer is not 0, that half is sent again.
send_message
        sty bufptr
        stx bufptr+1
        ldy #$00
        lda (bufptr),y                  ; already sent?
        bne receive_done
        inc sent_count
send_header
        ldy #$01
        lda (bufptr),y                  ; type
        jsr send_byte_crc
        iny
        tya                             ; A = 2
        clc
        adc (bufptr),y
        sta tx_len
        jsr send_byte_crc
        jsr send_crc
        bne send_header
        sta timer                       ; progress: restart the timeout
send_data
        ldy tx_len
send_data_loop
        cpy #$02
        beq send_data_crc
        lda (bufptr),y
        jsr send_byte_crc
        dey
        bne send_data_loop
send_data_crc
        jsr send_crc
        bne send_data
        tay
        lda #$01                        ; mark it as sent
        sta (bufptr),y
receive_done
        rts

; ----------------------------------------------------------------------
; give_up: the receive buffer was still in use.
give_up
        jmp end_conversation

; ----------------------------------------------------------------------
; receive_all: receive messages from the Queen until one has type 0.
receive_all
        jsr receive_byte_crc
        beq receive_done                ; type 0: the Queen is done
        sta rx_type
        jsr receive_byte_crc
        sta rx_len
        jsr check_crc
        sta timer
        bne receive_all                 ; checksum wrong: try again
        lda rx_type
        jsr handle_message
        jmp receive_all

; ----------------------------------------------------------------------
; receive_data: receive the data half of a message, last byte first.
; In: Y/X = low/high address of the buffer.
receive_data
        sty bufptr
        stx bufptr+1
        ldy #$00
        lda (bufptr),y
        bne give_up                     ; buffer still in use?
receive_again
        ldy rx_len
receive_loop
        cpy #$02
        beq receive_crc
        jsr receive_byte_crc
        sta (bufptr),y
        dey
        bne receive_loop
receive_crc
        jsr check_crc
        bne receive_again               ; checksum wrong: try again
        lda rx_len
        sec
        sbc #$02
        ldy #$02
        sta (bufptr),y
        lda rx_type
        dey
        sta (bufptr),y
        rts

; ----------------------------------------------------------------------
; check_crc: receive the 2 checksum bytes and send our answer.
; A correct message leaves the checksum at 0. Out: A = 0 if it was correct.
check_crc
        jsr receive_byte_crc
        jsr receive_byte_crc
        ldy #$00
        lda crc_hi
        ora crc_lo
        sty crc_lo
        sty crc_hi
        pha                             ; 0 = OK
        jsr send_byte
        pla
        rts

; ----------------------------------------------------------------------
; after_irq: runs after the PET's normal interrupt handler has finished.
after_irq
        bit options
        bvs reset_network               ; bit 6: reset
        bpl check_panic                 ; bit 7: STOP key off
        lda #$00
        sta stop_flag
        beq leave_irq

; ----------------------------------------------------------------------
; check_panic: if 6 or more keys are waiting and all of them are "@", reset the
; network. The manual gives this as the way out when the Queen does not answer.
check_panic
        ldy key_count
        cpy #$06
        bcs panic_keys
leave_irq
        jmp irq_exit
panic_keys
        lda #'@'                        ; "@"
panic_loop
        cmp keybuf-1,y
        bne leave_irq
        dey
        bne panic_loop
        sty key_count                   ; empty the keyboard buffer
reset_network
        jsr network_on
        jmp synerr

; ----------------------------------------------------------------------
; normal_irq: run the PET's normal interrupt handler, but come back to
; after_irq. This puts a fake interrupt on the stack, so the handler "returns"
; to us. It also sets up the keyboard port again first.
normal_irq
        lda #>after_irq                 ; return address = after_irq
        pha
        lda #<after_irq
        pha
        php                             ; fake status, A, X and Y
        pha
        pha
        pha
        jsr set_ports
        .byte $11, $c8, $30             ; keyboard PIA control A
        .byte $10, $00, $0f             ; keyboard PIA port A
        .byte $11, $ff, $04             ; keyboard PIA control A
        .byte $13, $f8, $01             ; keyboard PIA control B
        .byte $12, $00, $00             ; keyboard PIA port B
        .byte $13, $ff, $04             ; keyboard PIA control B
        .byte 0                         ; end of table
        jmp irq_normal

; ----------------------------------------------------------------------
; set_ports: set I/O registers from a table placed right after the JSR.
; Each entry is 3 bytes: register (offset from $E800), bits to keep, bits to
; set. A register of 0 ends the table, and the program carries on after it.
set_ports
        pla
        sta inline_ptr                  ; return address = table - 1
        pla
        sta inline_ptr+1
        ldy #$01
set_next
        lda (inline_ptr),y
        tax
        beq set_done
        iny
        lda io,x
        and (inline_ptr),y              ; bits to keep
        iny
        ora (inline_ptr),y              ; bits to set
        iny
        sta io,x
        bne set_next
set_done
        clc                             ; return to just after the table
        tya
        adc inline_ptr
        tay
        lda inline_ptr+1
        adc #$00
        pha
        tya
        pha
        lda wedge_code+1                ; repair the wedge, which uses $7A-$7B
        sta inline_ptr
        lda wedge_code+2
        sta inline_ptr+1
        rts

rom_end
; ----------------------------------------------------------------------
; Unused. $24 is what the empty part of the 2K ROM chip holds. From $9800 on,
; each byte equals the high byte of its own address, which is what a PET reads
; where no chip is fitted, so this part was probably never in the ROM.
        .fill $9800-rom_end, $24
        .fill 256, $98
        .fill 256, $99
        .fill 256, $9a
        .fill 256, $9b
        .fill 256, $9c
        .fill 256, $9d
        .fill 256, $9e
        .fill 256, $9f
