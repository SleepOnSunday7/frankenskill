#!/usr/bin/env python3
"""On/off battery: the same prompts with and without the skill, across model tiers.

REWRITE PER SKILL before you trust a result:
- PROMPTS: one prompt per dimension the skill's rules are meant to move. The example below is a
  single placeholder; replace it.
- TIERS: the same job at three capability levels.
- The judge rubric in score.py is written for an explainer; re-point DIMS and JUDGE_PROMPT there to
  your skill's dimensions.

Writes one JSONL row per cell and resumes: an errored or empty row is retried on the next run.
Score with score.py.

Provider knobs (see the battery README): BASE_URL points at OpenRouter by default; set it to a
local or other OpenAI-compatible server (e.g. http://127.0.0.1:8000/v1). The key is read from
KEY_FILE; leave it empty, or set API_KEY, to call a keyless local server and send no auth header.

Shape choices, each of which cost real debugging time:
- MAX_TOKENS is generous. A cap that truncates the longer skill-on answers scores them down and
  biases the test against the skill. A reasoning model with a low cap spends the budget thinking
  and returns nothing, which is why an empty completion is shouted, not swallowed.
- An empty completion is retried, never recorded as data.
- Arms are the same model with and without the skill. Any no-skill control must come from a FRESH
  context; an agent that already holds the skill in its context is not a control.
"""
import json
import time
import urllib.request
from os import environ
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results.jsonl"

# --- provider: point it anywhere OpenAI-compatible ---
BASE_URL = environ.get("LLM_BASE_URL", "https://openrouter.ai/api/v1")
KEY_FILE = Path(environ.get("LLM_KEY_FILE", str(Path.home() / ".config" / "openrouter.key")))
API_KEY = environ.get("LLM_API_KEY", "")   # overrides KEY_FILE; empty means no auth header

# --- point these at your skill and your dimensions ---
TIERS = {
    "weak": "qwen/qwen3.8-flash",
    "mid": "deepseek/deepseek-v4.1-flash",
    "strong": "z-ai/glm-5.3",
}
# REWRITE PER SKILL: one prompt per dimension a rule is meant to move.
PROMPTS = {
    "p1_thing": "What is a vector database?",
    # "p2_shape": "...",
}
REPEATS = 3
TEMPERATURE = 0.7
MAX_TOKENS = 1200
SKILL = Path("deliverables/<skill>/SKILL.md").read_text()
STYLE = "Answer plainly. No preamble. No em dashes. Return only the answer."


def api_key():
    if API_KEY:
        return API_KEY
    if KEY_FILE.exists():
        key = KEY_FILE.read_text().strip()
        if key:
            return key
    return ""   # keyless local server


def call(key, model, prompt, on):
    system = (STYLE + "\n\nFollow this skill:\n\n" + SKILL) if on else STYLE
    body = json.dumps({
        "model": model, "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": prompt}],
    }).encode()
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    for _ in range(3):
        try:
            req = urllib.request.Request(
                BASE_URL.rstrip("/") + "/chat/completions", data=body,
                headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=180) as r:
                msg = json.load(r)["choices"][0]["message"]
            txt = (msg.get("content") or "").strip()
            if txt:
                return txt
        except Exception:
            pass
        time.sleep(2)
    return None


def done_cells():
    d = {}
    if OUT.exists():
        for line in OUT.read_text().splitlines():
            if line.strip():
                o = json.loads(line)
                if not o.get("error"):
                    d[(o["tier"], o["condition"], o["prompt"], o["repeat"])] = o
    return d


def main():
    key = api_key()
    if not key:
        print("note: no key found; calling without Authorization (keyless local server).")
    done = done_cells()
    total = len(TIERS) * 2 * len(PROMPTS) * REPEATS
    print(f"cells: {len(done)}/{total} already complete")
    empties = 0
    for tier, model in TIERS.items():
        for cond in ("off", "on"):
            for pname, prompt in PROMPTS.items():
                for r in range(1, REPEATS + 1):
                    k = (tier, cond, pname, r)
                    if k in done:
                        continue
                    t0 = time.time()
                    text = call(key, model, prompt, cond == "on")
                    if not text:
                        empties += 1
                        print(f"WARNING: EMPTY completion {k} - a reasoning model with a low token "
                              f"cap spends it thinking and returns nothing; raise MAX_TOKENS")
                    rec = {"tier": tier, "condition": cond, "prompt": pname, "repeat": r,
                           "question": prompt, "text": text, "model": model,
                           "error": None if text else "empty"}
                    with OUT.open("a") as fh:
                        fh.write(json.dumps(rec) + "\n")
                    print(k, f"{time.time() - t0:.1f}s", len(text or ""))
    if empties:
        print(f"{empties} empty completions this run - fix MAX_TOKENS before scoring")
    else:
        print("no empty completions this run")
    print("DONE")


if __name__ == "__main__":
    main()
