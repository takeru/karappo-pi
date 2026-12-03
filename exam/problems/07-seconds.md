Show a seconds counter.

Task data:
- +0 u32: start value s

At frame number n, the value is s + n / 60 (integer division). Write it in decimal, without leading zeros, starting at the top-left corner (0, 0): digit i (from the left) is an 8x8 glyph from the font table with its top-left corner at (8*i, 0). A 1 bit in the font is white (0xFFFFFF); a 0 bit is black. Every other pixel is black (0). The value always fits in a u32.
