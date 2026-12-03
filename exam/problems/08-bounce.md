A 6x6 ball bounces around the screen.

Task data (all i32, signed):
- +0: start x
- +4: start y
- +8: dx (-5 to 5, not 0)
- +12: dy (-5 to 5, not 0)
- +16 (u32): color

At frame 0 the ball is at (start x, start y). At every later frame, move it once:
- x = x + dx. If x < 0: x = -x and dx = -dx. Else if x > 314: x = 628 - x and dx = -dx.
- y = y + dy. If y < 0: y = -y and dy = -dy. Else if y > 234: y = 468 - y and dy = -dy.

Draw the ball as x to x+5 and y to y+5 in the color. Every other pixel is black (0).
