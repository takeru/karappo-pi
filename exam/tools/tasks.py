"""The 10 graduation-exam problems: task data per seed, key script, and expected screens.

Each problem's text for the model is in exam/problems/<id>.md.
`make(seed)` returns a Case. The checker runs the app for `frames` frames and compares
the screen (low 24 bits) after each frame in `shots` with `expect[n]`.
"""
import random
import struct
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from kpi_emu import FONT_BYTES, H, W

SEEDS = [1, 2, 3, 4, 5]
WHITE = 0xFFFFFF


@dataclass
class Case:
    data: bytes
    frames: int
    expect: dict  # frame -> (H, W) uint32
    keys: Callable[[int], int] = field(default=lambda n: 0)


def blank():
    return np.zeros((H, W), dtype=np.uint32)


def rand_color(rng):
    # bright enough to differ from black in every channel combination
    while True:
        c = rng.randrange(0x202020, 0x1000000)
        if c != WHITE:
            return c


def u32(*xs):
    return struct.pack("<" + "I" * len(xs), *xs)


def i32(*xs):
    return struct.pack("<" + "i" * len(xs), *xs)


def draw_text(img, x, y, text: bytes, fg, bg=None):
    for i, ch in enumerate(text):
        for r in range(8):
            bits = FONT_BYTES[ch * 8 + r]
            for c in range(8):
                if bits & (0x80 >> c):
                    img[y + r, x + 8 * i + c] = fg
                elif bg is not None:
                    img[y + r, x + 8 * i + c] = bg


# ---------------------------------------------------------------- 01 fill
def p01(seed):
    rng = random.Random(seed * 100 + 1)
    color = rand_color(rng)
    img = blank() + np.uint32(color)
    return Case(u32(color), 3, {0: img, 2: img})


# ---------------------------------------------------------------- 02 stripes
def p02(seed):
    rng = random.Random(seed * 100 + 2)
    a, b = rand_color(rng), rand_color(rng)
    h = rng.randrange(3, 31)
    img = blank()
    for y in range(H):
        img[y, :] = a if (y // h) % 2 == 0 else b
    return Case(u32(a, b, h), 2, {1: img})


# ---------------------------------------------------------------- 03 rectangle
def p03(seed):
    rng = random.Random(seed * 100 + 3)
    w, h = rng.randrange(10, 200), rng.randrange(10, 150)
    x, y = rng.randrange(0, W - w + 1), rng.randrange(0, H - h + 1)
    color = rand_color(rng)
    img = blank()
    img[y:y + h, x:x + w] = color
    return Case(u32(x, y, w, h, color), 2, {1: img})


# ---------------------------------------------------------------- 04 moving square
def p04(seed):
    rng = random.Random(seed * 100 + 4)
    y, color = rng.randrange(0, H - 16 + 1), rand_color(rng)
    shots = range(300)  # every frame
    expect = {}
    for n in shots:
        img = blank()
        x = (n * 3) % 305
        img[y:y + 16, x:x + 16] = color
        expect[n] = img
    return Case(u32(y, color), 300, expect)


# ---------------------------------------------------------------- 05 move with keys
def p05(seed):
    rng = random.Random(seed * 100 + 5)
    x0, y0 = rng.randrange(0, 313) & ~1, rng.randrange(0, 233) & ~1
    color = rand_color(rng)
    # key script: segments of held keys, including diagonals, pushes into walls, and idle
    script = []
    while len(script) < 200:
        keys = rng.choice([0, 1, 2, 4, 8, 1 | 4, 2 | 8, 1 | 8, 2 | 4, 16, 1 | 2])
        script += [keys] * rng.randrange(5, 60)
    script = script[:200]
    shots = range(200)  # every frame
    expect, x, y = {}, x0, y0
    for n in range(200):
        k = script[n]
        if k & 1: y -= 2
        if k & 2: y += 2
        if k & 4: x -= 2
        if k & 8: x += 2
        x, y = min(max(x, 0), 312), min(max(y, 0), 232)
        if n in shots:
            img = blank()
            img[y:y + 8, x:x + 8] = color
            expect[n] = img
    return Case(u32(x0, y0, color), 200, expect, keys=lambda n: script[n])


# ---------------------------------------------------------------- 06 text
def p06(seed):
    rng = random.Random(seed * 100 + 6)
    n = rng.randrange(5, 31)
    text = bytes(rng.randrange(0x21, 0x7F) if rng.random() > 0.15 else 0x20 for _ in range(n))
    x, y = rng.randrange(0, W - 8 * n + 1), rng.randrange(0, H - 8 + 1)
    color = rand_color(rng)
    img = blank()
    draw_text(img, x, y, text, color)
    return Case(u32(x, y, color, n) + text, 2, {1: img})


# ---------------------------------------------------------------- 07 seconds counter
def p07(seed):
    rng = random.Random(seed * 100 + 7)
    s0 = [7, 95, 998, rng.randrange(1000, 99990), rng.randrange(100000, 4000000000)][seed - 1]
    shots = [0, 59, 60, 61, 299]
    expect = {}
    for n in shots:
        img = blank()
        draw_text(img, 0, 0, str(s0 + n // 60).encode(), WHITE, 0)
        expect[n] = img
    return Case(u32(s0), 300, expect)


# ---------------------------------------------------------------- 08 bouncing ball
def p08(seed):
    rng = random.Random(seed * 100 + 8)
    x, y = rng.randrange(0, 315), rng.randrange(0, 235)
    dx = rng.choice([-5, -4, -3, -2, -1, 1, 2, 3, 4, 5])
    dy = rng.choice([-5, -4, -3, -2, -1, 1, 2, 3, 4, 5])
    if seed == 1:   # lands exactly on the right edge (x = 314 + 1) to catch off-by-one
        x, dx = 300, 5
    if seed == 2:   # lands exactly on the bottom edge
        y, dy = 220, 5
    color = rand_color(rng)
    data = i32(x, y, dx, dy) + u32(color)
    shots = range(300)  # every frame
    expect = {}
    for n in range(300):
        if n > 0:
            x += dx
            if x < 0: x, dx = -x, -dx
            elif x > 314: x, dx = 628 - x, -dx
            y += dy
            if y < 0: y, dy = -y, -dy
            elif y > 234: y, dy = 468 - y, -dy
        if n in shots:
            img = blank()
            img[y:y + 6, x:x + 6] = color
            expect[n] = img
    return Case(data, 300, expect)


# ---------------------------------------------------------------- 09 game of life
def p09(seed):
    rng = random.Random(seed * 100 + 9)
    color = rand_color(rng)
    board = np.array([[1 if rng.random() < 0.3 else 0 for _ in range(40)] for _ in range(30)], dtype=np.uint8)
    data = u32(color) + board.tobytes()
    shots = range(31)  # every frame
    expect = {}
    b = board.copy()
    for n in range(31):
        if n > 0:
            nb = sum(np.roll(np.roll(b, dr, 0), dc, 1) for dr in (-1, 0, 1) for dc in (-1, 0, 1)
                     if (dr, dc) != (0, 0))
            b = ((nb == 3) | ((b == 1) & (nb == 2))).astype(np.uint8)
        if n in shots:
            img = np.kron(b.astype(np.uint32), np.ones((8, 8), dtype=np.uint32)) * np.uint32(color)
            expect[n] = img
    return Case(data, 31, expect)


# ---------------------------------------------------------------- 10 sorted bars
def p10(seed):
    rng = random.Random(seed * 100 + 10)
    n = rng.randrange(5, 41)
    vals = [rng.randrange(1, 241) for _ in range(n)]
    color = rand_color(rng)
    img = blank()
    for i, v in enumerate(sorted(vals)):
        img[H - v:H, 8 * i:8 * i + 6] = color
    return Case(u32(n, color) + bytes(vals), 2, {1: img})


PROBLEMS = {
    "01-fill": p01,
    "02-stripes": p02,
    "03-rectangle": p03,
    "04-moving-square": p04,
    "05-keys": p05,
    "06-text": p06,
    "07-seconds": p07,
    "08-bounce": p08,
    "09-life": p09,
    "10-sorted-bars": p10,
}
