"""Assemble and link one KPi app (.s) into a flat image at 0x10000000.

Toolchain (pick with KPI_TOOLCHAIN):
  gnu   : aarch64-elf-as / aarch64-elf-ld (macOS: brew install aarch64-elf-binutils)
          prefix can be changed with KPI_GNU_PREFIX (e.g. aarch64-linux-gnu-)
  clang : clang --target=aarch64-none-elf + ld.lld
Default: gnu if aarch64-elf-as (or the prefix) is found, else clang.
"""
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass

from elftools.elf.elffile import ELFFile

CODE_BASE = 0x10000000
CODE_MAX = 64 * 1024
MARCH = "armv8-a+nofp+nosimd"

LINKER_SCRIPT = f"""
ENTRY(frame)
SECTIONS
{{
  . = {CODE_BASE:#x};
  .text : {{ *(.text*) *(.rodata*) *(.data*) *(.bss*) *(COMMON) }}
  /DISCARD/ : {{ *(.comment) *(.note*) *(.eh_frame*) }}
}}
"""


@dataclass
class Image:
    code: bytes
    frame: int  # absolute address of `frame`


class BuildError(Exception):
    def __init__(self, stage, message):
        super().__init__(f"{stage}: {message}")
        self.stage = stage  # "assemble" | "link" | "image"
        self.message = message


def _toolchain():
    tc = os.environ.get("KPI_TOOLCHAIN")
    prefix = os.environ.get("KPI_GNU_PREFIX", "aarch64-elf-")
    if tc is None:
        tc = "gnu" if shutil.which(prefix + "as") else "clang"
    if tc == "gnu":
        return ([prefix + "as", f"-march={MARCH}"], [prefix + "ld"])
    return (["clang", "--target=aarch64-none-elf", f"-march={MARCH}", "-c", "-x", "assembler"],
            ["ld.lld"])


def build(source: str) -> Image:
    as_cmd, ld_cmd = _toolchain()
    with tempfile.TemporaryDirectory() as d:
        s, o, e, ld = (os.path.join(d, n) for n in ("app.s", "app.o", "app.elf", "link.ld"))
        with open(s, "w") as f:
            f.write(source if source.endswith("\n") else source + "\n")
        with open(ld, "w") as f:
            f.write(LINKER_SCRIPT)
        r = subprocess.run(as_cmd + [s, "-o", o], capture_output=True, text=True)
        if r.returncode != 0:
            raise BuildError("assemble", (r.stderr or r.stdout).replace(s, "app.s").strip())
        r = subprocess.run(ld_cmd + ["-T", ld, o, "-o", e], capture_output=True, text=True)
        if r.returncode != 0:
            raise BuildError("link", (r.stderr or r.stdout).replace(d + "/", "").strip())
        with open(e, "rb") as f:
            elf = ELFFile(f)
            sym = elf.get_section_by_name(".symtab")
            frames = [x for x in sym.iter_symbols() if x.name == "frame"] if sym else []
            if not frames:
                raise BuildError("image", "symbol `frame` not found")
            frame = frames[0]["st_value"]
            code = bytearray()
            for seg in elf.iter_segments():
                if seg["p_type"] != "PT_LOAD" or seg["p_memsz"] == 0:
                    continue
                off = seg["p_vaddr"] - CODE_BASE
                if off < 0:
                    raise BuildError("image", f"segment at {seg['p_vaddr']:#x} below code base")
                end = off + seg["p_memsz"]
                if len(code) < end:
                    code.extend(b"\0" * (end - len(code)))
                data = seg.data()
                code[off:off + len(data)] = data
    if len(code) > CODE_MAX:
        raise BuildError("image", f"code is {len(code)} bytes (max {CODE_MAX})")
    if not (CODE_BASE <= frame < CODE_BASE + len(code)) or frame % 4:
        raise BuildError("image", f"bad `frame` address {frame:#x}")
    return Image(bytes(code), frame)
