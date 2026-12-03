// 08-bounce: 6x6 ball that reflects off the screen edges
// app memory: +0 started flag, +4 x, +8 y, +12 dx, +16 dy
    .text
    .global frame
frame:
    ldr     w3, [x2]
    cbnz    w3, step
    ldp     w4, w5, [x1, #0x10]
    ldp     w6, w7, [x1, #0x18]
    mov     w3, #1
    str     w3, [x2]
    b       save
step:
    ldp     w4, w5, [x2, #4]
    ldp     w6, w7, [x2, #12]
    add     w4, w4, w6
    cmp     w4, #0
    b.ge    1f
    neg     w4, w4
    neg     w6, w6
    b       2f
1:  cmp     w4, #314
    b.le    2f
    mov     w8, #628
    sub     w4, w8, w4
    neg     w6, w6
2:  add     w5, w5, w7
    cmp     w5, #0
    b.ge    3f
    neg     w5, w5
    neg     w7, w7
    b       save
3:  cmp     w5, #234
    b.le    save
    mov     w8, #468
    sub     w5, w8, w5
    neg     w7, w7
save:
    stp     w4, w5, [x2, #4]
    stp     w6, w7, [x2, #12]
    mov     x9, x0
    ldr     x10, =76800
4:  str     wzr, [x9], #4
    subs    x10, x10, #1
    b.ne    4b
    ldr     w3, [x1, #0x20]         // color
    mov     x10, #1280
    madd    x11, x5, x10, x0
    add     x11, x11, x4, lsl #2
    mov     w6, #6
rows:
    stp     w3, w3, [x11]
    stp     w3, w3, [x11, #8]
    stp     w3, w3, [x11, #16]
    add     x11, x11, #1280
    subs    w6, w6, #1
    b.ne    rows
    mov     x0, #0
    ret
