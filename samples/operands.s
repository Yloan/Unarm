    .text
    .global _start
_start:
    add     x0, x1, x2
    add     w3, w4, w5, lsl #3
    sub     x6, x7, x8, lsr #4
    adds    w9, w10, w11, asr #31
    and     x12, x13, x14, ror #8
    eor     w15, w16, w17
    orr     x0, xzr, x1
    add     x0, x1, #1
    add     x2, x3, #1, lsl #12
    sub     sp, sp, #0x40
    add     x29, sp, #16
    subs    w0, w1, #4095
    add     x0, x1, w2, uxtb #2
    sub     w3, w4, w5, sxth
    add     x6, x7, x8, sxtx #1
    movz    x0, #0x1234
    movz    x1, #0xbeef, lsl #16
    movk    x2, #0xdead, lsl #48
    movn    w3, #0
    and     x0, x1, #0xff
    orr     w2, w3, #0xf0f0f0f0
    eor     x4, x5, #0x5555555555555555
    ands    w6, w7, #0x1
    and     x8, x9, #0xfffffffffffffffe
    sbfm    x0, x1, #0, #31
    ubfm    w2, w3, #4, #7
    bfm     x4, x5, #60, #3
    extr    x6, x7, x8, #12
    madd    x0, x1, x2, x3
    msub    w4, w5, w6, w7
    smaddl  x8, w9, w10, x11
    umulh   x12, x13, x14
    udiv    w0, w1, w2
    sdiv    x3, x4, x5
    lslv    x6, x7, x8
    rbit    w9, w10
    clz     x11, x12
    rev     x13, x14
    csel    x0, x1, x2, eq
    csinc   w3, w4, w5, ne
    csinv   x6, x7, x8, ge
    csneg   w9, w10, w11, lt
    ccmp    x0, #5, #0x4, hi
    ccmn    w1, w2, #0xf, le
    adc     x0, x1, x2
    sbcs    w3, w4, w5
1:  b       1b
    bl      _start
    b.ne    1b
    b.gt    2f
    cbz     x0, 1b
    cbnz    w1, 2f
    tbz     x2, #63, 1b
    tbnz    w3, #5, 2f
2:  br      x16
    blr     x17
    ret
    ret     x1
    adr     x0, _start
    adrp    x1, _start
    ldr     x0, [x1]
    ldr     w2, [x3, #4]
    ldr     x4, [sp, #32760]
    ldrb    w5, [x6, #4095]
    ldrh    w7, [x8, #2]
    ldrsb   x9, [x10, #1]
    ldrsh   w11, [x12, #2]
    ldrsw   x13, [x14, #8]
    str     x15, [x16, #8]
    strb    w17, [x18]
    ldr     x0, [x1, #8]!
    ldr     w2, [x3], #-4
    str     x4, [sp, #-16]!
    ldur    x5, [x6, #-1]
    sturh   w7, [x8, #3]
    ldr     x0, [x1, x2]
    ldr     x3, [x4, x5, lsl #3]
    ldr     w6, [x7, w8, uxtw #2]
    ldrh    w9, [x10, w11, sxtw #1]
    ldr     x12, [x13, x14, sxtx]
    strb    w15, [x16, x17]
    ldp     x29, x30, [sp], #16
    stp     x29, x30, [sp, #-32]!
    ldp     w0, w1, [x2, #8]
    stp     x3, x4, [x5, #-512]
    ldnp    x6, x7, [x8, #16]
    ldr     x0, 1b
    ldr     w1, 2b
    ldr     s0, [x1, #4]
    ldr     d1, [x2, #8]
    ldr     q2, [x3, #16]
    str     b3, [x4, #1]
    str     h4, [x5, #2]
    ldur    q5, [x6, #-1]
    ldr     d6, [x7], #8
    stp     d8, d9, [sp, #-16]!
    ldp     q0, q1, [x0, #32]
    ldp     s2, s3, [x1]
    ldr     q7, 1b
    ldxr    x0, [x1]
    stxr    w2, x3, [x4]
    ldarb   w5, [x6]
    stlxr   w7, w8, [sp]
    ldaxp   x9, x10, [x11]
    svc     #0
    brk     #0x3e8
    hvc     #0x1
    hint    #0
    udf     #0x10
    dmb     ish
    mrs     x0, tpidr_el0
    fadd    d0, d1, d2
    .inst   0x00000000
