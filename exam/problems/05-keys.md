Move an 8x8 square with the arrow keys.

Task data:
- +0 u32: start x
- +4 u32: start y
- +8 u32: color

The square's position starts at (start x, start y). In every frame, including frame 0, first update the position from the keys held now:
- up: y -= 2, down: y += 2, left: x -= 2, right: x += 2 (several keys can be held at once; apply each one)
- then clamp: x to 0..312 and y to 0..232

Then draw: the square covers x to x+7 and y to y+7 in the color; every other pixel is black (0).
