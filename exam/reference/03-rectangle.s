// 03-rectangle: black screen with one filled rectangle
    .text
    .global frame
frame:
    mov     x9, x0
    ldr     x4, =76800
1:  str     wzr, [x9], #4
    subs    x4, x4, #1
    b.ne    1b
    ldr     w3, [x1, #0x10]         // x
    ldr     w4, [x1, #0x14]         // y
    ldr     w5, [x1, #0x18]         // w
    ldr     w6, [x1, #0x1c]         // h
    ldr     w7, [x1, #0x20]         // color
    mov     x10, #1280
    madd    x11, x4, x10, x0
    add     x11, x11, x3, lsl #2
rows:
    mov     x12, x11
    mov     w13, w5
2:  str     w7, [x12], #4
    subs    w13, w13, #1
    b.ne    2b
    add     x11, x11, #1280
    subs    w6, w6, #1
    b.ne    rows
    mov     x0, #0
    ret
