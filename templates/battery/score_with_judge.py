#!/usr/bin/env python3
"""Block 2 of the battery: the judged path. Quality scores where no script can check.

    python3 score_with_judge.py proxies      # cheap mechanical proxies, no judge
    python3 score_with_judge.py judge        # the blind, multi-vote judge
    python3 score_with_judge.py calibrate 5  # sample 5 cells for you to hand-score

Reads the rubric from rubric.json (dims, judge prompt, judge model, vote count). That is the one
file to edit for a different skill. Writes judged.jsonl, one row per cell, resumable.

Rules baked in, each of which cost real debugging time:
- The judge sees the question and the answer only, never which arm produced it (blind).
- Each item is scored on its own, never head-to-head.
- The rubric says length and effort are not quality; a longer answer is not a better one.
- Each cell is judged several times; a per-dimension spread and a SPLIT VOTE flag expose the judge's
  disagreement instead of hiding it behind one sample.
- The judge is checked against the arm models; a judge from the same family is flagged.
- The prompt is filled by replace(), not .format(), so JSON braces cannot break it.
- An empty or unparsable completion is retried, never scored as zero.

One human call, batched and skippable: `calibrate` samples a few cells for you to hand-score into
calibration.jsonl; a later `judge` run reports agreement against it. Skip it and the run says the
judge is uncalibrated.
"""
import json
import re
import statistics
import sys
import time
import urllib.request
from os import environ
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results.jsonl"
JUDGE_OUT = ROOT / "judged.jsonl"
CALIB = ROOT / "calibration.jsonl"
RUBRIC = Path(environ.get("RUBRIC", str(ROOT / "rubric.json")))

# --- provider: same knobs as run_battery.py ---
BASE_URL = environ.get("LLM_BASE_URL", "https://openrouter.ai/api/v1")
KEY_FILE = Path(environ.get("LLM_KEY_FILE", str(Path.home() / ".config" / "openrouter.key")))
API_KEY = environ.get("LLM_API_KEY", "")


def load_rubric():
    if not RUBRIC.exists():
        sys.exit(f"rubric.json not found at {RUBRIC}; edit it for your skill (dims + prompt).")
    r = json.loads(RUBRIC.read_text())
    for f in ("dims", "prompt", "judge_model"):
        if not r.get(f):
            sys.exit(f"rubric.json is missing '{f}'.")
    return r


def api_key():
    if API_KEY:
        return API_KEY
    if KEY_FILE.exists():
        k = KEY_FILE.read_text().strip()
        if k:
            return k
    return ""   # keyless local server


def headers(key):
    h = {"Content-Type": "application/json"}
    if key:
        h["Authorization"] = "Bearer " + key
    return h


def rows():
    if not RESULTS.exists():
        sys.exit("results.jsonl not found; run run_battery.py first.")
    out = {}
    for line in RESULTS.read_text().splitlines():
        if line.strip():
            o = json.loads(line)
            if not o.get("error"):
                out[(o["tier"], o["condition"], o["prompt"], o["repeat"])] = o
    return list(out.values())


def family(model):
    s = model.split("/")[-1] if "/" in model else model
    return s.split("-")[0].lower()


def warn_same_family(rubric, cells):
    jf = family(rubric["judge_model"])
    arms = {family(o["model"]) for o in cells if o.get("model")}
    if jf in arms:
        print(f"WARNING: judge '{rubric['judge_model']}' shares a family with an arm model "
              f"({', '.join(sorted(arms))}). A same-family judge favours its own output; use a "
              f"judge from a different family.")


def judge_call(rubric, key, q, a):
    payload = {"model": rubric["judge_model"], "temperature": 0,
               "max_tokens": rubric.get("max_tokens", 2000),
               "messages": [{"role": "user",
                             "content": rubric["prompt"].replace("__Q__", q).replace("__A__", a)}]}
    payload.update(rubric.get("extra_body", {}))  # e.g. {"chat_template_kwargs": {"enable_thinking": false}}
    body = json.dumps(payload).encode()
    last = None
    for _ in range(3):
        try:
            req = urllib.request.Request(
                BASE_URL.rstrip("/") + "/chat/completions", data=body,
                headers=headers(key), method="POST")
            with urllib.request.urlopen(req, timeout=180) as r:
                txt = (json.load(r)["choices"][0]["message"].get("content") or "").strip()
            m = re.search(r"\{.*\}", txt, re.S)
            if m:
                return json.loads(m.group(0))
            last = "unparsable"
        except Exception as e:
            last = f"{type(e).__name__}: {e}"
        time.sleep(2)
    return {"error": str(last)}


def proxies():
    cells = {}
    for o in rows():
        cells.setdefault((o["tier"], o["condition"]), []).append(o["text"] or "")
    print(f"{'tier/cond':<14}{'n':>4}{'words':>8}{'em_dash':>9}")
    for (t, c), texts in sorted(cells.items()):
        em = sum(x.count("\u2014") for x in texts)
        words = statistics.mean(len(x.split()) for x in texts)
        print(f"{t + '/' + c:<14}{len(texts):>4}{words:>8.0f}{em:>9}")


def judge():
    rubric = load_rubric()
    key = api_key()
    if not key:
        print("note: no key found; calling without Authorization (keyless local server).")
    cells = rows()
    warn_same_family(rubric, cells)
    dims, votes = rubric["dims"], int(rubric.get("votes", 3))
    done = set()
    if JUDGE_OUT.exists():
        for line in JUDGE_OUT.read_text().splitlines():
            if line.strip():
                o = json.loads(line)
                if not o.get("error"):
                    done.add((o["tier"], o["condition"], o["prompt"], o["repeat"]))
    for o in cells:
        k = (o["tier"], o["condition"], o["prompt"], o["repeat"])
        if k in done:
            continue
        vs = [judge_call(rubric, key, o["question"], o["text"] or "") for _ in range(votes)]
        parsed = [v for v in vs if all(isinstance(v.get(d), (int, float)) for d in dims)]
        if not parsed:
            rec = {"tier": o["tier"], "condition": o["condition"], "prompt": o["prompt"],
                   "repeat": o["repeat"], "error": "no parseable votes", "votes": vs}
            print("WARNING: EMPTY/unparsable judge votes", k)
        else:
            mean = {d: statistics.mean(float(v[d]) for v in parsed) for d in dims}
            spread = {d: max(float(v[d]) for v in parsed) - min(float(v[d]) for v in parsed) for d in dims}
            rec = {"tier": o["tier"], "condition": o["condition"], "prompt": o["prompt"],
                   "repeat": o["repeat"], "mean": mean, "spread": spread,
                   "split": any(s > 0 for s in spread.values()), "votes": parsed}
            print(k, rec["mean"])
        with JUDGE_OUT.open("a") as fh:
            fh.write(json.dumps(rec) + "\n")

    J = [json.loads(l) for l in JUDGE_OUT.read_text().splitlines() if l.strip() and '"mean"' in l]
    tiers = sorted({o["tier"] for o in J})
    print("\noff -> on by tier (mean of per-cell means)")
    for d in dims:
        line = f"{d:<10}"
        for t in tiers:
            off = [o["mean"][d] for o in J if o["tier"] == t and o["condition"] == "off"]
            on = [o["mean"][d] for o in J if o["tier"] == t and o["condition"] == "on"]
            line += f"  {statistics.mean(off):.2f}->{statistics.mean(on):.2f}" if off and on else "  n/a"
        print(line)
    n = len(J)
    split = sum(1 for o in J if o.get("split"))
    print(f"\n{n} cells judged; {split} with a SPLIT VOTE across {votes} samples "
          f"({100 * split // max(n, 1)}%)")
    report_calibration(dims)


def report_calibration(dims):
    if not CALIB.exists():
        print("judge is UNCALIBRATED (no calibration.jsonl). Run "
              "'score_with_judge.py calibrate 5' and hand-score a few cells.")
        return
    filled = []
    for line in CALIB.read_text().splitlines():
        if line.strip():
            o = json.loads(line)
            if all(isinstance(o.get("your", {}).get(d), (int, float)) for d in dims):
                filled.append(o)
    if not filled:
        print("calibration.jsonl has no hand-scores yet; fill 'your' for a few cells.")
        return
    exact = tot = within1 = 0
    for o in filled:
        for d in dims:
            if isinstance(o.get("judge", {}).get(d), (int, float)):
                tot += 1
                diff = abs(o["judge"][d] - o["your"][d])
                exact += diff == 0
                within1 += diff <= 1
    if tot:
        print(f"calibration: {len(filled)} cells, exact {100 * exact // tot}%, "
              f"within-1 {100 * within1 // tot}% (trust the judge only if this is high enough)")


def calibrate(n):
    rubric = load_rubric()
    key = api_key()
    cells = rows()[:int(n)]
    if not cells:
        sys.exit("no cells to calibrate on; run run_battery.py first.")
    with CALIB.open("w") as fh:
        for o in cells:
            v = judge_call(rubric, key, o["question"], o["text"] or "")
            ok = all(isinstance(v.get(d), (int, float)) for d in rubric["dims"])
            rec = {"tier": o["tier"], "condition": o["condition"], "prompt": o["prompt"],
                   "repeat": o["repeat"], "question": o["question"], "answer": o["text"],
                   "judge": {d: v.get(d) for d in rubric["dims"]} if ok else {},
                   "your": {d: None for d in rubric["dims"]}}
            fh.write(json.dumps(rec) + "\n")
    print(f"wrote {len(cells)} cells to {CALIB}. Hand-score 'your' on each (0-2), then rerun 'judge'.")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "judge"
    if cmd == "proxies":
        proxies()
    elif cmd == "judge":
        judge()
    elif cmd == "calibrate":
        calibrate(sys.argv[2] if len(sys.argv) > 2 else 5)
    else:
        sys.exit("usage: score_with_judge.py proxies | judge | calibrate [N]")


if __name__ == "__main__":
    main()
