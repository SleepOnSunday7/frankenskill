#!/usr/bin/env python3
"""Score a battery: cheap mechanical proxies, then a blind judge. Usage: score.py proxies|judge

The judge sees the question and the answer only, never which arm produced it.

REWRITE PER SKILL: the DIMS and JUDGE_PROMPT below score an EXPLAINER. They are the worked
example, not a default: replace them with the dimensions your skill's rules are meant to move.

Judge pitfalls, baked in:
- A large token budget. A reasoning model spends the budget thinking and returns no content if the
  cap is low, which silently drops every cell.
- Filled by replace(), not .format(), so literal JSON braces cannot break the prompt.
- An empty completion is retried, never scored as zero.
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

# --- provider: same knobs as run.py ---
BASE_URL = environ.get("LLM_BASE_URL", "https://openrouter.ai/api/v1")
KEY_FILE = Path(environ.get("LLM_KEY_FILE", str(Path.home() / ".config" / "openrouter.key")))
API_KEY = environ.get("LLM_API_KEY", "")
JUDGE_MODEL = "minimax/minimax-m3"
JUDGE_MAX_TOKENS = 2000

# --- EXAMPLE ONLY: an explainer rubric. Replace DIMS and JUDGE_PROMPT for your skill. ---
DIMS = ["glossed", "concrete", "meaning", "shape_fit", "offer"]
JUDGE_PROMPT = (
    "You are scoring one explanation of a concept, blind to how it was produced.\n"
    "Question: __Q__\n\nAnswer:\n__A__\n\n"
    "Score each 0-2 (0 absent, 1 partial, 2 clear):\n"
    "- glossed: terms of art defined at first use\n"
    "- concrete: at least one concrete example\n"
    "- meaning: says what it means for the reader\n"
    "- shape_fit: the structure fits the kind of concept\n"
    "- offer: offers to go deeper or produce an artifact\n"
    'Reply with ONLY JSON: {"glossed":n,"concrete":n,"meaning":n,"shape_fit":n,'
    '"offer":n,"note":"<=12 words"}'
)


def api_key():
    if API_KEY:
        return API_KEY
    if KEY_FILE.exists():
        k = KEY_FILE.read_text().strip()
        if k:
            return k
    return ""


def headers(key):
    h = {"Content-Type": "application/json"}
    if key:
        h["Authorization"] = "Bearer " + key
    return h


def rows():
    out = {}
    for line in RESULTS.read_text().splitlines():
        if line.strip():
            o = json.loads(line)
            if not o.get("error"):
                out[(o["tier"], o["condition"], o["prompt"], o["repeat"])] = o
    return list(out.values())


def proxies():
    cells = {}
    for o in rows():
        cells.setdefault((o["tier"], o["condition"]), []).append(o["text"] or "")
    print(f"{'tier/cond':<14}{'n':>4}{'words':>8}{'em_dash':>9}{'example%':>10}{'offer%':>8}")
    for (t, c), texts in sorted(cells.items()):
        ex = sum(1 for x in texts if re.search(
            r"\b(for example|e\.g\.|imagine|suppose|say you)\b", x, re.I))
        of = sum(1 for x in texts if re.search(
            r"\b(break it down|go deeper|diagram|a file|want me to)\b", x, re.I))
        em = sum(x.count("\u2014") for x in texts)
        words = statistics.mean(len(x.split()) for x in texts)
        print(f"{t + '/' + c:<14}{len(texts):>4}{words:>8.0f}{em:>9}"
              f"{100 * ex / len(texts):>9.0f}%{100 * of / len(texts):>7.0f}%")


def judge_call(key, q, a):
    body = json.dumps({"model": JUDGE_MODEL, "temperature": 0, "max_tokens": JUDGE_MAX_TOKENS,
                       "messages": [{"role": "user",
                                     "content": JUDGE_PROMPT.replace("__Q__", q).replace("__A__", a)}]}).encode()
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


def judge():
    key = api_key()
    if not key:
        print("note: no key found; calling without Authorization (keyless local server).")
    done = set()
    if JUDGE_OUT.exists():
        for line in JUDGE_OUT.read_text().splitlines():
            if line.strip():
                o = json.loads(line)
                if not o.get("error"):
                    done.add((o["tier"], o["condition"], o["prompt"], o["repeat"]))
    for o in rows():
        k = (o["tier"], o["condition"], o["prompt"], o["repeat"])
        if k in done:
            continue
        s = judge_call(key, o["question"], o["text"] or "")
        rec = {"tier": o["tier"], "condition": o["condition"], "prompt": o["prompt"],
               "repeat": o["repeat"], **s}
        with JUDGE_OUT.open("a") as fh:
            fh.write(json.dumps(rec) + "\n")
        print(k, s)

    J = [json.loads(l) for l in JUDGE_OUT.read_text().splitlines() if l.strip()]

    def ok(o):
        return all(isinstance(o.get(d), (int, float)) for d in DIMS)

    tiers = sorted({o["tier"] for o in J})
    print("\noff -> on by tier")
    for d in DIMS:
        line = f"{d:<10}"
        for t in tiers:
            off = [o[d] for o in J if o["tier"] == t and o["condition"] == "off" and ok(o)]
            on = [o[d] for o in J if o["tier"] == t and o["condition"] == "on" and ok(o)]
            line += f"  {sum(off) / len(off):.2f}->{sum(on) / len(on):.2f}" if off and on else "  n/a"
        print(line)


def main():
    {"proxies": proxies, "judge": judge}[sys.argv[1]]()


if __name__ == "__main__":
    main()
