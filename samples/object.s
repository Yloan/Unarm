    .text
    .type   helper, %function
helper:
    add     w0, w0, #1
    ret
    .type   other, %function
other:
    b       helper
    b.ne    other
    tbz     w0, #3, helper + 4

    .section .text.startup, "ax"
    .global main
    .type   main, %function
main:
    stp     x29, x30, [sp, #-16]!
    mov     x29, sp
    nop
    nop
    nop
1:  cbnz    w0, 1b
    ldp     x29, x30, [sp], #16
    ret
