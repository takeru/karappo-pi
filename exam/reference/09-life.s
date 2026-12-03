// 09-life: Conway's game of life on a 40x30 torus, 8x8 px cells
// app memory: +0 started flag, +0x1000 board A, +0x2000 board B
    .text
    .global frame
frame:
    add     x3, x2, #0x1000         // A (current)
    add     x4, x2, #0x2000         // B (next)
    ldr     w5, [x2]
    cbnz    w5, step
    add     x6, x1, #0x14
    mov     x7, x3
    mov     w8, #1200
1:  ldrb    w9, [x6], #1
    strb    w9, [x7], #1
    subs    w8, w8, #1
    b.ne    1b
    mov     w5, #1
    str     w5, [x2]
    b       draw
step:
    mov     w5, #0                  // r
rloop:
    sub     w6, w5, #1
    cmp     w5, #0
    mov     w7, #29
    csel    w6, w7, w6, eq          // row above
    add     w7, w5, #1
    cmp     w5, #29
    csel    w7, wzr, w7, eq         // row below
    mov     w8, #40
    mul     w6, w6, w8
    mul     w7, w7, w8
    mul     w9, w5, w8
    add     x6, x3, x6
    add     x7, x3, x7
    add     x9, x3, x9
    mov     w10, #0                 // c
cloop:
    sub     w11, w10, #1
    cmp     w10, #0
    mov     w12, #39
    csel    w11, w12, w11, eq       // left
    add     w12, w10, #1
    cmp     w10, #39
    csel    w12, wzr, w12, eq       // right
    ldrb    w13, [x6, x11]
    ldrb    w14, [x6, x10]
    add     w13, w13, w14
    ldrb    w14, [x6, x12]
    add     w13, w13, w14
    ldrb    w14, [x9, x11]
    add     w13, w13, w14
    ldrb    w14, [x9, x12]
    add     w13, w13, w14
    ldrb    w14, [x7, x11]
    add     w13, w13, w14
    ldrb    w14, [x7, x10]
    add     w13, w13, w14
    ldrb    w14, [x7, x12]
    add     w13, w13, w14
    ldrb    w14, [x9, x10]          // self
    cmp     w13, #3
    cset    w15, eq
    cmp     w13, #2
    cset    w16, eq
    and     w16, w16, w14
    orr     w15, w15, w16
    sub     x16, x9, x3
    add     x16, x16, x4
    strb    w15, [x16, x10]
    add     w10, w10, #1
    cmp     w10, #40
    b.lo    cloop
    add     w5, w5, #1
    cmp     w5, #30
    b.lo    rloop
    mov     x6, x4
    mov     x7, x3
    mov     w8, #1200
2:  ldrb    w9, [x6], #1
    strb    w9, [x7], #1
    subs    w8, w8, #1
    b.ne    2b
draw:
    ldr     w5, [x1, #0x10]         // color
    mov     x6, x3
    mov     w7, #0                  // r
drow:
    mov     w8, #0                  // c
dcol:
    ldrb    w9, [x6], #1
    cmp     w9, #0
    csel    w10, wzr, w5, eq
    mov     w11, #10240
    mul     w11, w7, w11
    add     x11, x0, x11
    add     x11, x11, x8, lsl #5
    mov     w12, #8
3:  stp     w10, w10, [x11]
    stp     w10, w10, [x11, #8]
    stp     w10, w10, [x11, #16]
    stp     w10, w10, [x11, #24]
    add     x11, x11, #1280
    subs    w12, w12, #1
    b.ne    3b
    add     w8, w8, #1
    cmp     w8, #40
    b.lo    dcol
    add     w7, w7, #1
    cmp     w7, #30
    b.lo    drow
    mov     x0, #0
    ret
