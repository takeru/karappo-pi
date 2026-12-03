// 06-text: draw a string with the 8x8 font table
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
    ldr     w5, [x1, #0x18]         // color
    ldr     w6, [x1, #0x1c]         // length
    add     x7, x1, #0x20           // text
    mov     x8, #0x18000000         // font
    mov     x10, #1280
    madd    x9, x4, x10, x0
    add     x9, x9, x3, lsl #2      // top-left of current char
    cbz     w6, done
chr:
    ldrb    w11, [x7], #1
    add     x12, x8, x11, lsl #3    // glyph
    mov     x13, x9
    mov     w14, #8
grow:
    ldrb    w15, [x12], #1
    mov     x16, x13
    mov     w17, #0x80
gcol:
    tst     w15, w17
    b.eq    2f
    str     w5, [x16]
2:  add     x16, x16, #4
    lsr     w17, w17, #1
    cbnz    w17, gcol
    add     x13, x13, #1280
    subs    w14, w14, #1
    b.ne    grow
    add     x9, x9, #32
    subs    w6, w6, #1
    b.ne    chr
done:
    mov     x0, #0
    ret
