Draw a line of text with the font table.

Task data:
- +0 u32: left x
- +4 u32: top y
- +8 u32: color
- +12 u32: number of characters n
- +16: n bytes of ASCII text (0x20 to 0x7E)

Character i is drawn as an 8x8 glyph with its top-left corner at (x + 8*i, y). A 1 bit in the font is a pixel in the color; a 0 bit stays black. Every other pixel is black (0). The text always fits on the screen.
