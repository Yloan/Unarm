    .text
    .global _start
    .type   _start, %function
_start:
/* mov / cmp / cmn / neg : arithmetic */
    add     x29, sp, #0
    add     sp, x1, #0
    add     x1, x2, #0
    subs    xzr, x0, #0x10
    subs    wzr, w1, w2, lsl #2
    subs    xzr, sp, x2
    subs    xzr, x3, w4, uxtb
    subs    xzr, xzr, x1
    adds    wzr, w0, #1
    adds    xzr, x1, x2
    sub     x0, xzr, x1
    subs    w2, wzr, w3, asr #4
    sbc     x4, xzr, x5
    sbcs    w6, wzr, w7
    sub     x7, x8, x9
    add     sp, sp, x2, lsl #3
/* mov / mvn / tst : logic */
    orr     x0, xzr, x1
    orr     w0, wzr, w1, lsl #3
    orr     w2, wzr, #0xf0f0f0f0
    orr     x3, xzr, #0xff
    orr     w4, wzr, #0xffff0000
    orr     sp, xzr, #0xff
    orn     x5, xzr, x6
    orn     w7, wzr, w8, lsr #2
    ands    xzr, x0, #1
    ands    wzr, w1, w2
    ands    x3, x4, x5
/* mov : wide immediates */
    movz    w0, #0x2a
    movz    x1, #0xbeef, lsl #16
    movz    w2, #0, lsl #16
    movn    w3, #0
    movn    x4, #0
    movn    w5, #5
    movn    x6, #0x12, lsl #32
    movn    w7, #0xffff
    movn    x8, #0xffff
    movk    x9, #0xdead, lsl #48
/* shifts, extensions, bit fields */
    sbfm    w0, w1, #0, #7
    sbfm    x2, x3, #0, #15
    sbfm    x4, x5, #0, #31
    sbfm    w6, w7, #3, #31
    sbfm    x8, x9, #60, #7
    sbfm    x10, x11, #4, #11
    ubfm    w0, w1, #0, #7
    ubfm    w2, w3, #0, #15
    ubfm    x4, x5, #0, #7
    ubfm    x6, x7, #3, #63
    ubfm    x8, x9, #61, #60
    ubfm    w10, w11, #28, #7
    ubfm    w12, w13, #4, #11
    bfm     x0, x1, #56, #7
    bfm     w2, w3, #4, #11
    bfm     w4, wzr, #29, #3
    extr    w0, w1, w1, #5
    extr    x2, x3, x4, #5
    lslv    x0, x1, x2
    lsrv    w3, w4, w5
    asrv    x6, x7, x8
    rorv    w9, w10, w11
/* conditional select */
    csinc   w0, wzr, wzr, ne
    csinc   x1, x2, x2, eq
    csinc   x3, x4, x5, eq
    csinc   w6, w7, wzr, eq
    csinc   w8, wzr, wzr, al
    csinv   x9, xzr, xzr, lt
    csinv   w10, w11, w11, hi
    csneg   x12, x13, x13, ge
    csneg   w14, wzr, wzr, eq
/* multiplications */
    madd    x0, x1, x2, xzr
    msub    w3, w4, w5, wzr
    smaddl  x6, w7, w8, xzr
    umaddl  x9, w10, w11, xzr
    smsubl  x12, w13, w14, xzr
    umsubl  x15, w16, w17, xzr
    madd    x0, x1, x2, x3
    .size   _start, . - _start

    .type   hints, %function
hints:
    hint    #0
    hint    #1
    hint    #2
    hint    #3
    hint    #4
    hint    #5
    hint    #25
    hint    #29
    hint    #34
    hint    #50
    b       _start
    bl      1f
    cbz     x0, hints
1:  ret
    .size   hints, . - hints
