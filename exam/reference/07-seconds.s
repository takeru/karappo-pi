// 07-seconds: show start + frame/60 in decimal at (0,0), white on black
    .text
    .global frame
frame:
    mov     x9, x0
    ldr     x4, =76800
1:  str     wzr, [x9], #4
    subs    x4, x4, #1
    b.ne    1b
    ldr     x3, [x1]
    mov     x4, #60
    udiv    x3, x3, x4
    ldr     w4, [x1, #0x10]
    add     x3, x3, x4              // seconds
    sub     sp, sp, #32
    mov     x5, #0                  // digit count
    mov     x6, #10
dig:
    udiv    x7, x3, x6
    msub    x8, x7, x6, x3
    add     x8, x8, #'0'
    strb    w8, [sp, x5]
    add     x5, x5, #1
    mov     x3, x7
    cbnz    x3, dig
    mov     w4, #0xFFFFFF           // white
    mov     x9, x0
    mov     x8, #0x18000000
chr:
    sub     x5, x5, #1
    ldrb    w11, [sp, x5]
    add     x12, x8, x11, lsl #3
    mov     x13, x9
    mov     w14, #8
grow:
    ldrb    w15, [x12], #1
    mov     x16, x13
    mov     w17, #0x80
gcol:
    tst     w15, w17
    csel    w10, w4, wzr, ne
    str     w10, [x16], #4
    lsr     w17, w17, #1
    cbnz    w17, gcol
    add     x13, x13, #1280
    subs    w14, w14, #1
    b.ne    grow
    add     x9, x9, #32
    cbnz    x5, chr
    add     sp, sp, #32
    mov     x0, #0
    ret
