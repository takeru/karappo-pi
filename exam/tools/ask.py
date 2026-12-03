"""Have a model (llama-server or any OpenAI-compatible server) take the graduation exam.

  python exam/tools/ask.py --url http://1080ti.local:8080 --label qwen35-4b-q4
  python exam/tools/ask.py --label qwen35-4b-q4 --regrade      # grade saved answers again

Writes runs/exam/<label>/: <problem>/seed<k>.txt (raw answer), .s (extracted code),
results.jsonl and summary.md. Uses only the standard library plus the grader's deps.
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from grade import EXAM_DIR, grade_source  # noqa: E402
from tasks import PROBLEMS, SEEDS  # noqa: E402

REPO = os.path.dirname(EXAM_DIR)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def extract_code(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    blocks = re.findall(r"```[\w+-]*[ \t]*\n(.*?)(?:```|\Z)", text, flags=re.S)
    for b in blocks:
        if re.search(r"\bframe\b", b):
            return b
    if blocks:
        return blocks[0]
    return text


def ask(url, model, system, user, seed, temperature, max_tokens, think):
    body = {
        "model": model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "seed": seed,
    }
    if not think:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(req, timeout=1800) as r:
        res = json.load(r)
    msg = res["choices"][0]["message"]
    content = msg.get("content") or ""
    if msg.get("reasoning_content"):
        content = "<think>" + msg["reasoning_content"] + "</think>\n" + content
    return content, res.get("usage", {}), time.time() - t, res["choices"][0].get("finish_reason")


STAGE_JA = {"assemble": "アセンブルで失敗", "link": "リンクで失敗", "image": "frame がない など"}
STATUS_JA = {"ok": "正解", "wrong": "画面がちがう", "exception": "例外", "timeout": "時間切れ",
             "quit": "すぐ終了した", "bad_return": "戻り値がおかしい"}


def summarize(label, rows):
    total = len(rows)
    ok = sum(r["ok"] for r in rows)
    kinds = {}
    for r in rows:
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    lines = [f"# 卒業試験：{label}", "",
             f"正答率：**{ok}/{total}（{100 * ok / max(total, 1):.0f}%）**　目安は 5〜30%", "",
             "| 問題 | 正解 | 種ごと |", "|---|---|---|"]
    for pid in PROBLEMS:
        rs = sorted((r for r in rows if r["problem"] == pid), key=lambda r: r["seed"])
        if rs:
            lines.append(f"| {pid} | {sum(r['ok'] for r in rs)}/{len(rs)} | "
                         + " ".join("○" if r["ok"] else "×" for r in rs) + " |")
    lines += ["", "失敗の内訳（例外の図鑑の v0）", "", "| 結果 | 本数 |", "|---|---|"]
    for k, v in sorted(kinds.items(), key=lambda kv: -kv[1]):
        lines.append(f"| {k} | {v} |")
    toks = [r["completion_tokens"] for r in rows if r.get("completion_tokens")]
    secs = [r["seconds"] for r in rows if r.get("seconds")]
    if toks:
        lines += ["", f"出力トークン：平均 {sum(toks) / len(toks):.0f}、最大 {max(toks)}"]
    if secs:
        lines.append(f"1 本の時間：平均 {sum(secs) / len(secs):.1f} 秒")
    cut = sum(1 for r in rows if r.get("finish_reason") == "length")
    if cut:
        lines.append(f"長さの上限で切れた答え：{cut} 本")
    return "\n".join(lines) + "\n"


def grade_one(pid, seed, source):
    res = grade_source(pid, source)
    r = next((x for x in res["seeds"] if x["seed"] == seed), None)
    if res["stage"] != "run":
        kind, ok, detail = STAGE_JA[res["stage"]], False, res.get("detail", "")
    elif res["lint"]:
        kind, ok, detail = "約束事の違反（lint）", False, "; ".join(res["lint"])
    else:
        kind, ok, detail = STATUS_JA[r["status"]], r["status"] == "ok", r.get("detail", "")
    return {"problem": pid, "seed": seed, "ok": ok, "kind": kind, "detail": detail[:500]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8080")
    ap.add_argument("--label", required=True, help="name of this run, e.g. qwen35-4b-q4")
    ap.add_argument("--model", default="kpi", help="model name sent to the server")
    ap.add_argument("--problems", default="all", help="comma-separated ids, or all")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--max-tokens", type=int, default=4096)
    ap.add_argument("--parallel", type=int, default=4, help="requests at once (match llama-server -np)")
    ap.add_argument("--think", action="store_true", help="leave thinking mode on")
    ap.add_argument("--regrade", action="store_true", help="do not ask; grade the saved answers")
    a = ap.parse_args()

    pids = list(PROBLEMS) if a.problems == "all" else a.problems.split(",")
    out = os.path.join(REPO, "runs", "exam", a.label)
    system = read(os.path.join(EXAM_DIR, "prompts", "system.md"))
    jobs = [(pid, seed) for pid in pids for seed in SEEDS]

    def work(job):
        pid, seed = job
        d = os.path.join(out, pid)
        os.makedirs(d, exist_ok=True)
        txt = os.path.join(d, f"seed{seed}.txt")
        meta = {}
        if a.regrade:
            if not os.path.exists(txt):
                return None
            answer = read(txt)
            mp = os.path.join(d, f"seed{seed}.meta.json")
            if os.path.exists(mp):
                meta = json.loads(read(mp))
        else:
            user = read(os.path.join(EXAM_DIR, "problems", pid + ".md"))
            answer, usage, secs, finish = ask(a.url, a.model, system, user, seed, a.temperature,
                                              a.max_tokens, a.think)
            meta = {"completion_tokens": usage.get("completion_tokens"),
                    "prompt_tokens": usage.get("prompt_tokens"), "seconds": round(secs, 2),
                    "finish_reason": finish}
            with open(txt, "w", encoding="utf-8") as f:
                f.write(answer)
            with open(os.path.join(d, f"seed{seed}.meta.json"), "w") as f:
                json.dump(meta, f)
        code = extract_code(answer)
        with open(os.path.join(d, f"seed{seed}.s"), "w", encoding="utf-8") as f:
            f.write(code)
        row = grade_one(pid, seed, code)
        row.update(meta)
        print(f"{pid} seed{seed}: {'○' if row['ok'] else '×'} {row['kind']} {row['detail'][:100]}", flush=True)
        return row

    with cf.ThreadPoolExecutor(max_workers=1 if a.regrade else a.parallel) as ex:
        rows = [r for r in ex.map(work, jobs) if r]
    with open(os.path.join(out, "results.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    summary = summarize(a.label, rows)
    with open(os.path.join(out, "summary.md"), "w", encoding="utf-8") as f:
        f.write(summary)
    print("\n" + summary)


if __name__ == "__main__":
    main()
