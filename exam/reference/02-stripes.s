// 02-stripes: rows alternate color A / color B every h rows
    .text
    .global frame
frame:
    ldr     w3, [x1, #0x10]         // A
    ldr     w4, [x1, #0x14]         // B
    ldr     w5, [x1, #0x18]         // h
    mov     w6, #0                  // y
row:
    udiv    w7, w6, w5
    tst     w7, #1
    csel    w8, w3, w4, eq
    mov     w9, #320
1:  str     w8, [x0], #4
    subs    w9, w9, #1
    b.ne    1b
    add     w6, w6, #1
    cmp     w6, #240
    b.lo    row
    mov     x0, #0
    ret
