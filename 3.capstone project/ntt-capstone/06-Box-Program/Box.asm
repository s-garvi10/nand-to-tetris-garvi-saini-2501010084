// Nand to Tetris Capstone - K = 84
// Box: row 84 through 103, one 16-pixel word wide.
// Hold any key to draw; release all keys to erase.

(START)
    @KBD
    D=M
    @DRAW
    D;JGT
    @CLEAR
    0;JMP

(DRAW)
    @19072
    D=A
    @R13
    M=D
    @20
    D=A
    @R14
    M=D

(DRAW_LOOP)
    @R13
    A=M
    M=-1
    @32
    D=A
    @R13
    M=D+M
    @R14
    MD=M-1
    @DRAW_LOOP
    D;JGT
    @START
    0;JMP

(CLEAR)
    @19072
    D=A
    @R13
    M=D
    @20
    D=A
    @R14
    M=D

(CLEAR_LOOP)
    @R13
    A=M
    M=0
    @32
    D=A
    @R13
    M=D+M
    @R14
    MD=M-1
    @CLEAR_LOOP
    D;JGT
    @START
    0;JMP
