Draw horizontal stripes over the whole screen.

Task data:
- +0 u32: color A
- +4 u32: color B
- +8 u32: stripe height h (3 to 30)

Pixel row y uses color A if (y / h) is even (integer division), otherwise color B. Every pixel of the screen is A or B.
