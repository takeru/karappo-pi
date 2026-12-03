"""A stand-in for the Pi: runs a KPi app's `frame` in an emulator (Unicorn).

Only for Step 1 (picking a model before the real body exists). The real judge
is the Pi from Step 3. Differences we know of: Unicorn does not enforce EL0
(system registers are reachable), alignment checks may differ, and the time
limit is an instruction count instead of 100 ms.
"""
import random
from dataclasses import dataclass, field

import numpy as np
from unicorn import (Uc, UcError, UC_ARCH_ARM64, UC_MODE_ARM, UC_PROT_READ, UC_PROT_WRITE,
                     UC_PROT_EXEC, UC_HOOK_MEM_INVALID, UC_HOOK_INTR,
                     UC_MEM_READ_UNMAPPED, UC_MEM_WRITE_UNMAPPED, UC_MEM_FETCH_UNMAPPED,
                     UC_MEM_WRITE_PROT, UC_MEM_READ_PROT, UC_MEM_FETCH_PROT)
from unicorn import arm64_const as A
from unicorn.arm64_const import (UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2, UC_ARM64_REG_SP,
                                 UC_ARM64_REG_PC, UC_ARM64_REG_X30)

ALL_X = [getattr(A, f"UC_ARM64_REG_X{i}") for i in range(31)]

from build import CODE_BASE, Image

W, H = 320, 240
TRAMP = 0x0FFFF000
FONT = 0x18000000
SCREEN = 0x20000000
SCREEN_SIZE = 0x4B000  # 320*240*4, already a multiple of 4 KB
INPUT = 0x28000000
APPMEM = 0x30000000
APPMEM_SIZE = 0x10000
STACK = 0x37FFC000
STACK_SIZE = 0x4000
STACK_TOP = STACK + STACK_SIZE

REGIONS = [
    (TRAMP, 0x1000, "踏み台"),
    (CODE_BASE, 0x10000, "コード"),
    (FONT, 0x1000, "フォントの表"),
    (SCREEN, SCREEN_SIZE, "画面"),
    (INPUT, 0x1000, "入力ページ"),
    (APPMEM, APPMEM_SIZE, "アプリ用メモリ"),
    (STACK, STACK_SIZE, "スタック"),
]

DEFAULT_LIMIT = 20_000_000  # instructions per frame


def region_name(addr):
    for base, size, name in REGIONS:
        if base <= addr < base + size:
            return name
    return "どの領域でもない"


def make_font():
    """Stand-in 8x8 font. Fixed random glyphs (so answers cannot hard-code a real font).
    0x00-0x20 and 0x7F are blank."""
    rng = random.Random(0x6B7069)
    font = bytearray(128 * 8)
    for c in range(0x21, 0x7F):
        for r in range(8):
            font[c * 8 + r] = rng.randrange(1, 256)
    return bytes(font)


FONT_BYTES = make_font()


@dataclass
class FrameResult:
    status: str  # "ok" | "exception" | "timeout"
    ret: int = 0
    detail: str = ""
    pc: int = 0


@dataclass
class Run:
    status: str = "ok"  # "ok" | "exception" | "timeout" | "quit" (returned 1) | "bad_return"
    frame: int = -1
    detail: str = ""
    shots: dict = field(default_factory=dict)  # frame number -> (H, W) uint32 array
    last: tuple = None  # (frame number, screen) of the latest screenshot


class Emu:
    def __init__(self, image: Image, task_data: bytes, limit=DEFAULT_LIMIT):
        self.image = image
        self.limit = limit
        uc = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
        r, w, x = UC_PROT_READ, UC_PROT_WRITE, UC_PROT_EXEC
        uc.mem_map(TRAMP, 0x1000, r | x)
        uc.mem_map(CODE_BASE, 0x10000, r | x)
        uc.mem_map(FONT, 0x1000, r)
        uc.mem_map(SCREEN, SCREEN_SIZE, r | w)
        uc.mem_map(INPUT, 0x1000, r)
        uc.mem_map(APPMEM, APPMEM_SIZE, r | w)
        uc.mem_map(STACK, STACK_SIZE, r | w)
        uc.mem_write(TRAMP, bytes.fromhex("010000d4") + bytes.fromhex("00000014"))  # svc #0; b .
        uc.mem_write(CODE_BASE, image.code)
        uc.mem_write(FONT, FONT_BYTES)
        if len(task_data) > 0x1000 - 0x10:
            raise ValueError("task data too long")
        uc.mem_write(INPUT + 0x0C, len(task_data).to_bytes(4, "little"))
        uc.mem_write(INPUT + 0x10, task_data)
        self.fault = None
        uc.hook_add(UC_HOOK_MEM_INVALID, self._on_bad_mem)
        uc.hook_add(UC_HOOK_INTR, self._on_intr)
        self.uc = uc

    _KIND = {
        UC_MEM_READ_UNMAPPED: "読み込み（地図にない番地）",
        UC_MEM_WRITE_UNMAPPED: "書き込み（地図にない番地）",
        UC_MEM_FETCH_UNMAPPED: "命令の取り出し（地図にない番地）",
        UC_MEM_WRITE_PROT: "書き込み（書けない領域）",
        UC_MEM_READ_PROT: "読み込み（読めない領域）",
        UC_MEM_FETCH_PROT: "命令の取り出し（実行できない領域）",
    }

    def _on_bad_mem(self, uc, access, address, size, value, user):
        kind = self._KIND.get(access, f"access {access}")
        self.fault = f"データアボート: {kind} 番地 {address:#x}（{region_name(address)}）"
        return False

    def _on_intr(self, uc, intno, user):
        pc = uc.reg_read(UC_ARM64_REG_PC)
        if intno == 2:
            self.fault = f"svc は使えない（PC {pc - 4:#x}）"
        else:
            self.fault = f"例外 {intno}（PC {pc:#x}）"
        uc.emu_stop()

    def run_frame(self, n: int, keys: int) -> FrameResult:
        uc = self.uc
        uc.mem_write(INPUT, n.to_bytes(8, "little") + keys.to_bytes(4, "little"))
        for reg in ALL_X:
            uc.reg_write(reg, 0)
        uc.reg_write(UC_ARM64_REG_X0, SCREEN)
        uc.reg_write(UC_ARM64_REG_X1, INPUT)
        uc.reg_write(UC_ARM64_REG_X2, APPMEM)
        uc.reg_write(UC_ARM64_REG_SP, STACK_TOP)
        uc.reg_write(UC_ARM64_REG_X30, TRAMP)
        self.fault = None
        try:
            uc.emu_start(self.image.frame, TRAMP, count=self.limit)
        except UcError as e:
            pc = uc.reg_read(UC_ARM64_REG_PC)
            return FrameResult("exception", detail=self.fault or f"{e}（PC {pc:#x}）", pc=pc)
        pc = uc.reg_read(UC_ARM64_REG_PC)
        if self.fault:
            return FrameResult("exception", detail=self.fault, pc=pc)
        if pc != TRAMP:
            return FrameResult("timeout", detail=f"{self.limit:,} 命令で終わらない（PC {pc:#x}）", pc=pc)
        return FrameResult("ok", ret=uc.reg_read(UC_ARM64_REG_X0))

    def screen(self):
        raw = self.uc.mem_read(SCREEN, W * H * 4)
        return np.frombuffer(bytes(raw), dtype="<u4").reshape(H, W).copy()


def run_app(image: Image, task_data: bytes, frames: int, keys_at, shots, on_shot=None,
            limit=DEFAULT_LIMIT) -> Run:
    """Run `frames` frames. keys_at(n) -> u32. After each frame in `shots`, take a screenshot.
    If on_shot(n, img) returns a message, stop there with status "wrong".
    Without on_shot, screenshots are kept in run.shots."""
    emu = Emu(image, task_data, limit)
    run = Run()
    want = set(shots)
    for n in range(frames):
        fr = emu.run_frame(n, keys_at(n))
        if fr.status != "ok":
            run.status, run.frame, run.detail = fr.status, n, fr.detail
            return run
        if fr.ret == 1:
            run.status, run.frame, run.detail = "quit", n, "x0=1（終了）を返した"
            return run
        if fr.ret != 0:
            run.status, run.frame, run.detail = "bad_return", n, f"x0={fr.ret:#x} を返した（0 か 1 のはず）"
            return run
        if n in want:
            img = emu.screen()
            run.last = (n, img)
            if on_shot is None:
                run.shots[n] = img
            else:
                msg = on_shot(n, img)
                if msg:
                    run.status, run.frame, run.detail = "wrong", n, msg
                    return run
    return run
