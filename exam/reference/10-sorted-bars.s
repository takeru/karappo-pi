// 10-sorted-bars: sort the values, draw one 6 px wide bar per value from the bottom
    .text
    .global frame
frame:
    ldr     w3, [x1, #0x10]         // n
    add     x4, x1, #0x18
    mov     x5, x2
    mov     w6, w3
copy:
    ldrb    w7, [x4], #1
    strb    w7, [x5], #1
    subs    w6, w6, #1
    b.ne    copy
    mov     w6, #1                  // insertion sort
outer:
    cmp     w6, w3
    b.hs    sorted
    ldrb    w7, [x2, x6]            // key
    mov     w8, w6                  // j
inner:
    cbz     w8, place
    sub     w9, w8, #1
    ldrb    w10, [x2, x9]
    cmp     w10, w7
    b.ls    place
    strb    w10, [x2, x8]
    mov     w8, w9
    b       inner
place:
    strb    w7, [x2, x8]
    add     w6, w6, #1
    b       outer
sorted:
    mov     x11, x0
    ldr     x12, =76800
1:  str     wzr, [x11], #4
    subs    x12, x12, #1
    b.ne    1b
    ldr     w5, [x1, #0x14]         // color
    mov     w6, #0                  // i
bar:
    ldrb    w7, [x2, x6]
    mov     w8, #240
    sub     w8, w8, w7
    mov     w10, #1280
    mul     w8, w8, w10
    add     x8, x0, x8
    add     x8, x8, x6, lsl #5
    mov     w9, w7
2:  stp     w5, w5, [x8]
    stp     w5, w5, [x8, #8]
    stp     w5, w5, [x8, #16]
    add     x8, x8, #1280
    subs    w9, w9, #1
    b.ne    2b
    add     w6, w6, #1
    cmp     w6, w3
    b.lo    bar
    mov     x0, #0
    ret
