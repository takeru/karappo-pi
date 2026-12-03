Draw a bar chart of the values, sorted from smallest to largest.

Task data:
- +0 u32: number of values n (1 to 40)
- +4 u32: color
- +8: n bytes, the values (1 to 240, unsorted, may repeat)

Sort the values in ascending order. Bar i (0-based, in sorted order) with value v covers x = 8i to 8i+5 and y = 240-v to 239. Bars are the color; every other pixel is black (0).
