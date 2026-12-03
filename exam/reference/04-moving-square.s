// 04-moving-square: 16x16 square, left x = (frame*3) mod 305
    .text
    .global frame
frame:
    mov     x9, x0
    ldr     x4, =76800
1:  str     wzr, [x9], #4
    subs    x4, x4, #1
    b.ne    1b
    ldr     x5, [x1]                // frame number
    mov     x6, #3
    mul     x5, x5, x6
    mov     x6, #305
    udiv    x7, x5, x6
    msub    x5, x7, x6, x5          // x
    ldr     w3, [x1, #0x10]         // y
    ldr     w4, [x1, #0x14]         // color
    mov     x10, #1280
    madd    x11, x3, x10, x0
    add     x11, x11, x5, lsl #2
    mov     w6, #16
rows:
    mov     x12, x11
    mov     w13, #16
2:  str     w4, [x12], #4
    subs    w13, w13, #1
    b.ne    2b
    add     x11, x11, #1280
    subs    w6, w6, #1
    b.ne    rows
    mov     x0, #0
    ret
