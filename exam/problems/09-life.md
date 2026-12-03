Run Conway's Game of Life.

Task data:
- +0 u32: color
- +4: 1200 bytes, the starting board: 30 rows of 40 cells, row by row from the top. 1 = alive, 0 = dead.

At frame 0, show the starting board. At every later frame, advance the board by exactly one generation and show it.
- The board wraps around: the neighbor to the left of column 0 is column 39, the row above row 0 is row 29, and so on. Each cell has 8 neighbors.
- A live cell with 2 or 3 live neighbors stays alive. A dead cell with exactly 3 live neighbors becomes alive. Every other cell is dead in the next generation.

Each cell is an 8x8 block: cell (row r, column c) covers pixels x = 8c to 8c+7, y = 8r to 8r+7. Live cells are the color; dead cells are black (0).
