// 05-keys: 8x8 square moved 2 px per frame by the arrow keys, clamped to the screen
// app memory: +0 started flag, +4 x, +8 y
    .text
    .global frame
frame:
    ldr     w3, [x2]
    cbnz    w3, have
    ldr     w4, [x1, #0x10]
    ldr     w5, [x1, #0x14]
    str     w4, [x2, #4]
    str     w5, [x2, #8]
    mov     w3, #1
    str     w3, [x2]
have:
    ldr     w4, [x2, #4]            // x
    ldr     w5, [x2, #8]            // y
    ldr     w6, [x1, #8]            // keys
    tbz     w6, #0, 1f
    sub     w5, w5, #2
1:  tbz     w6, #1, 1f
    add     w5, w5, #2
1:  tbz     w6, #2, 1f
    sub     w4, w4, #2
1:  tbz     w6, #3, 1f
    add     w4, w4, #2
1:  cmp     w4, #0
    csel    w4, wzr, w4, lt
    mov     w7, #312
    cmp     w4, w7
    csel    w4, w7, w4, gt
    cmp     w5, #0
    csel    w5, wzr, w5, lt
    mov     w7, #232
    cmp     w5, w7
    csel    w5, w7, w5, gt
    str     w4, [x2, #4]
    str     w5, [x2, #8]
    // clear
    mov     x9, x0
    ldr     x10, =76800
2:  str     wzr, [x9], #4
    subs    x10, x10, #1
    b.ne    2b
    // draw
    ldr     w3, [x1, #0x18]         // color
    mov     x10, #1280
    madd    x11, x5, x10, x0
    add     x11, x11, x4, lsl #2
    mov     w6, #8
rows:
    stp     w3, w3, [x11]
    stp     w3, w3, [x11, #8]
    stp     w3, w3, [x11, #16]
    stp     w3, w3, [x11, #24]
    add     x11, x11, #1280
    subs    w6, w6, #1
    b.ne    rows
    mov     x0, #0
    ret
