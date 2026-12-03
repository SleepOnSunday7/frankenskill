#!/usr/bin/env python3
"""On/off battery: the same prompts with and without the skill, across model tiers.

Configure below. Writes one JSONL row per cell and resumes: an errored or empty row is retried on
the next run. Score with score.py.

Shape choices, each of which cost real debugging time:
- MAX_TOKENS is generous. A cap that truncates the longer skill-on answers scores them down and
  biases the test against the skill.
- An empty completion is retried, never recorded as data.
- Arms are the same model with and without the skill. Any no-skill control must come from a FRESH
  context; an agent that already holds the skill in its context is not a control.
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results.jsonl"

TIERS = {
    "weak": "qwen/qwen3.8-flash",
    "mid": "deepseek/deepseek-v4.1-flash",
    "strong": "z-ai/glm-5.3",
}
PROMPTS = {
    "p1_thing": "What is a vector database?",
}
REPEATS = 3
TEMPERATURE = 0.7
MAX_TOKENS = 1200
SKILL = Path("deliverables/<skill>/SKILL.md").read_text()
STYLE = "Answer plainly. No preamble. No em dashes. Return only the answer."


KEY_FILE = Path.home() / ".config" / "openrouter.key"   # one line: the OpenRouter key


def or_key():
    if KEY_FILE.exists():
        key = KEY_FILE.read_text().strip()
        if key:
            return key
    sys.exit(f"put your OpenRouter key in {KEY_FILE}")


def call(key, model, prompt, on):
    system = (STYLE + "\n\nFollow this skill:\n\n" + SKILL) if on else STYLE
    body = json.dumps({
        "model": model, "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": prompt}],
    }).encode()
    for _ in range(3):
        try:
            req = urllib.request.Request(
                "https://openrouter.ai/api/v1/chat/completions", data=body,
                headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
                method="POST")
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
    key = or_key()
    done = done_cells()
    total = len(TIERS) * 2 * len(PROMPTS) * REPEATS
    print(f"cells: {len(done)}/{total} already complete")
    for tier, model in TIERS.items():
        for cond in ("off", "on"):
            for pname, prompt in PROMPTS.items():
                for r in range(1, REPEATS + 1):
                    k = (tier, cond, pname, r)
                    if k in done:
                        continue
                    t0 = time.time()
                    text = call(key, model, prompt, cond == "on")
                    rec = {"tier": tier, "condition": cond, "prompt": pname, "repeat": r,
                           "question": prompt, "text": text, "model": model,
                           "error": None if text else "empty"}
                    with OUT.open("a") as fh:
                        fh.write(json.dumps(rec) + "\n")
                    print(k, f"{time.time() - t0:.1f}s", len(text or ""))
    print("DONE")


if __name__ == "__main__":
    main()
