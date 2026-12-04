#!/usr/bin/env python3
"""Block 3 of the battery: the routing check. Does the skill fire when it should, and stay quiet
when it should not? [LLM] decides, [Script] scores. No judge, no human.

    python3 check_routing.py <skill_dir> [routing_cases.json]

Input:  a skill directory (its SKILL.md description is the trigger text) and a case list.
Role:   a forced yes/no per case, counted into precision and recall.
Output: precision, recall, and the false positives and false negatives; exit 1 on any false positive.

A false positive (the skill fires on a near-miss) is the silent failure: the output still looks like
an answer, so nobody notices the wrong skill fired. A false negative is visible (the skill simply did
not fire). So the check fails on a false positive and only reports a false negative.

routing_cases.json holds the router model and the cases. That is the one file to edit.
"""
import json
import re
import sys
import time
import urllib.request
from os import environ
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES_FILE = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "routing_cases.json"

BASE_URL = environ.get("LLM_BASE_URL", "https://openrouter.ai/api/v1")
KEY_FILE = Path(environ.get("LLM_KEY_FILE", str(Path.home() / ".config" / "openrouter.key")))
API_KEY = environ.get("LLM_API_KEY", "")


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


def description(skill_dir):
    text = (Path(skill_dir) / "SKILL.md").read_text()
    m = re.search(r'^description:\s*"?([^"\n]+)', text, re.M)
    if not m:
        sys.exit("SKILL.md has no description; routing needs the trigger text.")
    return m.group(1).strip()


def route(cfg, key, desc, ask):
    prompt = ("You are a router. Decide whether ONE skill should be used to answer a request.\n\n"
              f"Skill trigger: {desc}\n\nRequest: {ask}\n\n"
              'Answer with ONLY JSON: {"use": true} if this skill should be used, '
              'or {"use": false} if it should not.')
    payload = {"model": cfg["model"], "temperature": 0, "max_tokens": cfg.get("max_tokens", 200),
               "messages": [{"role": "user", "content": prompt}]}
    payload.update(cfg.get("extra_body", {}))   # e.g. {"chat_template_kwargs": {"enable_thinking": false}}
    body = json.dumps(payload).encode()
    last = None
    for _ in range(3):
        try:
            req = urllib.request.Request(
                BASE_URL.rstrip("/") + "/chat/completions", data=body,
                headers=headers(key), method="POST")
            with urllib.request.urlopen(req, timeout=120) as r:
                txt = (json.load(r)["choices"][0]["message"].get("content") or "").strip()
            m = re.search(r'"use"\s*:\s*(true|false)', txt, re.I)
            if m:
                return m.group(1).lower() == "true"
            last = "unparsable"
        except Exception as e:
            last = f"{type(e).__name__}: {e}"
        time.sleep(2)
    return None   # failed; do not count as a decision


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: check_routing.py <skill_dir> [routing_cases.json]")
    if not CASES_FILE.exists():
        sys.exit(f"routing_cases.json not found at {CASES_FILE}; edit it for your skill.")
    cfg = json.loads(CASES_FILE.read_text())
    cases, key = cfg["cases"], api_key()
    desc = description(sys.argv[1])
    if not key:
        print("note: no key found; calling without Authorization (keyless local server).")
    print(f"trigger text: {desc}\n")

    tp = fp = fn = tn = failed = 0
    fps, fns = [], []
    for c in cases:
        fired = route(cfg, key, desc, c["ask"])
        want = bool(c["should_trigger"])
        if fired is None:
            failed += 1
            mark = "ERROR"
        elif fired and want:
            tp += 1; mark = "ok"
        elif fired and not want:
            fp += 1; fps.append(c["ask"]); mark = "FALSE POSITIVE"
        elif not fired and want:
            fn += 1; fns.append(c["ask"]); mark = "false negative"
        else:
            tn += 1; mark = "ok"
        print(f"{'FIRE' if fired else 'quiet':<6}want={'yes' if want else 'no ':<3} {mark:<15} {c['ask']}")

    fired_n = tp + fp
    precision = tp / fired_n if fired_n else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0
    acc = (tp + tn) / max(len(cases) - failed, 1)
    print(f"\ncases {len(cases)} | fired {fired_n} | precision {precision:.2f} | "
          f"recall {recall:.2f} | accuracy {acc:.2f}" + (f" | {failed} errored" if failed else ""))
    if fps:
        print("FALSE POSITIVES (fired on a near-miss; the silent failure):")
        for a in fps:
            print("  -", a)
    if fns:
        print("false negatives (did not fire; visible, reported not failed):")
        for a in fns:
            print("  -", a)
    sys.exit(1 if fp else 0)


if __name__ == "__main__":
    main()
