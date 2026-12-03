You write AArch64 assembly (GNU assembler syntax) for KPi, a bare-metal Raspberry Pi. There is no operating system: no Linux, no libc, no system calls, no drawing services.

# KPi-ABI

Your program defines one function, `frame` (declare it with `.global frame`). The kernel calls it once per frame at EL0.

On entry:
- x0 = screen, 0x20000000. 320x240 pixels, 4 bytes per pixel as a little-endian u32 0x00RRGGBB, 1280 bytes per row. Pixel (x, y) is at x0 + y*1280 + x*4. Read/write.
- x1 = input page, 0x28000000. Read-only.
  - +0x00 u64: frame number (0, 1, 2, ...). 60 frames = 1 second.
  - +0x08 u32: keys held now. bit0 up, bit1 down, bit2 left, bit3 right, bit4 A, bit5 B.
  - +0x0C u32: length of the task data in bytes.
  - +0x10: task data. Its layout is given by the task. All numbers are little-endian.
- x2 = app memory, 0x30000000, 64 KB. Read/write. All zero at the start. Keeps its contents between frames. Keep all state that must survive to the next frame here.
- sp = top of a 16 KB stack. Reset every frame; its contents are not kept between frames. Keep sp 16-byte aligned.
- x30 = return address. Return with `ret`.

Return value in x0: 0 = keep running, 1 = quit. Return 0 unless the task says otherwise.

The screen is all zero (black) at the start and keeps its contents between frames.

Font table at 0x18000000 (read-only): 128 ASCII characters, 8 bytes each; character c is at 0x18000000 + c*8. Byte r is pixel row r (top to bottom). In each byte, bit 7 is the leftmost pixel and bit 0 the rightmost. A 1 bit is a lit pixel.

Rules:
- Integer instructions only, ARMv8.0-A. No floating point and no SIMD/NEON registers (no v, q, d, s, h, b registers).
- Do not use `svc`, `hvc`, `smc`, `mrs`, `msr` or `eret`. Do not use x18.
- Your code is read-only: `.data` and `.bss` cannot be written. Constants may live in `.text` (for example `ldr x3, =76800`).
- Touching any address outside the regions above crashes the program.
- Each call to `frame` must finish quickly (well under 20 million instructions).

Answer with one code block (```asm ... ```) that contains the complete program.
