Move a 16x16 square from left to right, wrapping around.

Task data:
- +0 u32: top y of the square (the square always fits vertically)
- +4 u32: color

At frame number n, the left edge of the square is x = (n * 3) mod 305. The square covers x to x+15 and y to y+15. Every other pixel is black (0), so the square from the previous frame must not remain.
