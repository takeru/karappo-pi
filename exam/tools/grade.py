"""Grade KPi apps against the graduation exam in the emulator.

  python exam/tools/grade.py 03-rectangle path/to/app.s     # one file, all 5 seeds
  python exam/tools/grade.py --reference                     # check every reference answer
"""
import argparse
import json
import os
import re
import struct
import sys
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import BuildError, build  # noqa: E402
from kpi_emu import run_app  # noqa: E402
from tasks import PROBLEMS, SEEDS  # noqa: E402

EXAM_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FORBIDDEN = re.compile(r"^\s*(?:[A-Za-z_.$][\w.$]*:\s*)?(svc|hvc|smc|eret|mrs|msr)\b", re.I | re.M)


def lint(source: str):
    """Things the emulator would not catch the same way the Pi does."""
    problems = []
    for m in FORBIDDEN.finditer(re.sub(r"//.*|/\*.*?\*/", "", source, flags=re.S)):
        problems.append(f"`{m.group(1)}` は使えない")
    if re.search(r"\bx18\b", source):
        problems.append("x18 は使えない")
    return sorted(set(problems))


def compare(got, want):
    diff = (got & 0xFFFFFF) != want
    bad = int(diff.sum())
    if bad == 0:
        return None
    y, x = map(int, np.argwhere(diff)[0])
    return f"{bad} 画素がちがう。最初は (x={x}, y={y})：期待 {int(want[y, x]):06X}、実際 {int(got[y, x]) & 0xFFFFFF:06X}"


def grade_source(pid: str, source: str, png_dir=None):
    """Returns {"stage": ..., "passed": n, "seeds": [...], "detail": ...}."""
    out = {"problem": pid, "lint": lint(source), "seeds": []}
    try:
        image = build(source)
    except BuildError as e:
        out.update(stage=e.stage, passed=0, detail=e.message[:2000])
        return out
    out["stage"] = "run"
    for seed in SEEDS:
        case = PROBLEMS[pid](seed)
        run = run_app(image, case.data, case.frames, case.keys, case.expect.keys(),
                      on_shot=lambda n, img: compare(img, case.expect[n]))
        r = {"seed": seed, "status": run.status}
        if run.status != "ok":
            r["frame"], r["detail"] = run.frame, run.detail
        if png_dir and run.last:
            write_png(os.path.join(png_dir, f"seed{seed}-f{run.last[0]}.png"), run.last[1])
        out["seeds"].append(r)
    out["passed"] = sum(1 for r in out["seeds"] if r["status"] == "ok") if not out["lint"] else 0
    return out


def write_png(path, img):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    h, w = img.shape
    rgb = np.stack([(img >> 16) & 255, (img >> 8) & 255, img & 255], axis=-1).astype(np.uint8)
    raw = b"".join(b"\0" + rgb[y].tobytes() for y in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) \
        + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def summary_line(res):
    marks = "".join("○" if r["status"] == "ok" else "×" for r in res["seeds"]) or "-" * len(SEEDS)
    why = res.get("detail") if res["stage"] != "run" else next(
        (f"seed{r['seed']} f{r['frame']} {r['status']}: {r['detail']}" for r in res["seeds"] if r["status"] != "ok"), "")
    if res["lint"]:
        why = "lint: " + "; ".join(res["lint"]) + (" / " + why if why else "")
    return f"{res['problem']:<18} {res['stage']:<9} {res['passed']}/{len(SEEDS)} {marks}  {why[:160]}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("problem", nargs="?")
    ap.add_argument("source", nargs="?")
    ap.add_argument("--reference", action="store_true", help="grade exam/reference/*.s")
    ap.add_argument("--png", help="save the last screenshot of each seed here")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.reference:
        ok = True
        for pid in PROBLEMS:
            with open(os.path.join(EXAM_DIR, "reference", pid + ".s")) as f:
                res = grade_source(pid, f.read(), a.png and os.path.join(a.png, pid))
            print(summary_line(res))
            ok &= res["passed"] == len(SEEDS)
        sys.exit(0 if ok else 1)
    if not (a.problem and a.source):
        ap.error("problem and source are required (or --reference)")
    with open(a.source) as f:
        res = grade_source(a.problem, f.read(), a.png)
    print(json.dumps(res, ensure_ascii=False, indent=1) if a.json else summary_line(res))


if __name__ == "__main__":
    main()
