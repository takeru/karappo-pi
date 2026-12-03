Draw one filled rectangle on a black screen.

Task data:
- +0 u32: left x
- +4 u32: top y
- +8 u32: width w (at least 1)
- +12 u32: height h (at least 1)
- +16 u32: color

Pixels with x <= px < x+w and y <= py < y+h are the color. Every other pixel is black (0). The rectangle always fits on the screen.
