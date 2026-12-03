// 01-fill: fill the screen with the color in task data
    .text
    .global frame
frame:
    ldr     w3, [x1, #0x10]         // color
    ldr     x4, =76800              // 320*240 pixels
1:  str     w3, [x0], #4
    subs    x4, x4, #1
    b.ne    1b
    mov     x0, #0
    ret
