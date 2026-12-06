#!/usr/bin/env python3
"""Routing gate: does the skill fire on the right asks and stay quiet on near-misses?

Routing is tested as a forced choice, never by a judge. Two modes:

    check_routing.py --skill <dir> --cases cases.json            static keyword lint (no model)
    check_routing.py --skill <dir> --cases cases.json --live     ask the model, count hits and misses

The gate is false-positive first: a near-miss that fires fails the run even when
every positive also fires, because an over-triggering skill runs the wrong skill
and nobody notices. Hold out two or three positives in the cases file and never
tune the description against them.

Cases file (required):

    {"positive": ["...", "..."], "near_miss": ["...", "..."]}

Live mode calls an OpenAI-compatible /chat/completions endpoint (LLM_BASE_URL,
LLM_MODEL). Exit code is non-zero on a false positive (or, in live mode, a missed
positive).
"""

import argparse
import json
import os
import re
import sys
import urllib.request

LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "http://127.0.0.1:8000/v1")
LLM_MODEL = os.environ.get("LLM_MODEL", "local-model")
API_KEY = os.environ.get("LLM_API_KEY", "not-needed")

PROMPT = """A single skill is available to an assistant. Decide whether the assistant should
load it for the user request below.

SKILL DESCRIPTION:
__DESC__

USER REQUEST:
__REQ__

Answer ONLY with JSON: {"load": true} or {"load": false}."""

PLACEHOLDER = re.compile(r"<(?:[a-z]|[a-z][^<>\n]*\s[^<>\n]*)>")


def placeholders(strings):
    """Return the strings that still hold template text such as <the job>."""
    return [s for s in strings if PLACEHOLDER.search(s)]


CHOICE_PROMPT = """An assistant has these skills. Pick the one it should load for the
user request below, or none.

SKILLS:
__LIST__

USER REQUEST:
__REQ__

Answer ONLY with JSON: {"skill": "<exact skill name>"} or {"skill": "none"}."""


def name_of(skill_dir):
    text = open(os.path.join(skill_dir, "SKILL.md"), encoding="utf-8").read()
    m = re.search(r"^name:\s*(.+)$", text, re.M)
    return m.group(1).strip().strip('"').strip("'") if m else ""


def build_choice_prompt(skills, req):
    listing = "\n".join("- %s: %s" % (s["name"], s["description"]) for s in skills)
    return re.sub(r"__(LIST|REQ)__",
                  lambda m: {"__LIST__": listing, "__REQ__": req}[m.group(0)], CHOICE_PROMPT)


def ask_choice(skills, req):
    body = json.dumps({
        "model": LLM_MODEL, "max_tokens": 200, "temperature": 0.0,
        "messages": [{"role": "user", "content": build_choice_prompt(skills, req)}],
    }).encode()
    r = urllib.request.Request(
        LLM_BASE_URL.rstrip("/") + "/chat/completions", data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + API_KEY})
    with urllib.request.urlopen(r, timeout=120) as resp:
        out = (json.loads(resp.read())["choices"][0]["message"]["content"] or "").strip()
    m = re.search(r'"skill"\s*:\s*"([^"]+)"', out)
    return m.group(1) if m else None


def description_of(skill_dir):
    text = open(os.path.join(skill_dir, "SKILL.md"), encoding="utf-8").read()
    m = re.search(r"^description:\s*(.+)$", text, re.M)
    return m.group(1).strip().strip('"').strip("'") if m else ""


def keywords(text):
    return {w for w in re.findall(r"[a-z]{4,}", text.lower())}


def ask(desc, req):
    body = json.dumps({
        "model": LLM_MODEL, "max_tokens": 200, "temperature": 0.0,
        "messages": [{"role": "user",
                      "content": PROMPT.replace("__DESC__", desc).replace("__REQ__", req)}],
    }).encode()
    r = urllib.request.Request(
        LLM_BASE_URL.rstrip("/") + "/chat/completions", data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + API_KEY})
    with urllib.request.urlopen(r, timeout=120) as resp:
        out = (json.loads(resp.read())["choices"][0]["message"]["content"] or "").strip()
    m = re.search(r'"load"\s*:\s*(true|false)', out, re.I)
    return None if not m else m.group(1).lower() == "true"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", required=True)
    ap.add_argument("--cases", required=True,
                    help="your cases JSON: a filled-in copy of templates/routing_cases.json")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--others", help="JSON list of {name, description} for the other installed skills (needs --live)")
    args = ap.parse_args()
    if args.others and not args.live:
        ap.error("--others needs --live")

    cases = json.load(open(args.cases, encoding="utf-8"))
    positives = cases.get("positive", [])
    near = cases.get("near_miss", [])
    left = placeholders(positives + near)
    if left:
        print("error: %s still holds template placeholders; replace every <...> with real "
              "text: %s" % (args.cases, "; ".join(repr(s) for s in left)), file=sys.stderr)
        return 2
    desc = description_of(args.skill)

    if not args.live:
        kd = keywords(desc)
        misses = [q for q in positives if not (keywords(q) & kd)]
        risky = [q for q in near if len(keywords(q) & kd) >= 2]
        print("check_routing (static): %s" % os.path.basename(args.skill.rstrip("/")))
        print("  description keywords: %d" % len(kd))
        for q in misses:
            print("  WARN positive shares no keyword with the description: %r" % q)
        for q in risky:
            print("  WARN near-miss shares keywords (over-trigger risk): %r" % q)
        print("  positives checked %d, near-misses checked %d" % (len(positives), len(near)))
        print("  RESULT: LINT ONLY, %d warning(s). Not a gate: run with --live." % (len(misses) + len(risky)))
        return 0

    if args.others:
        target = name_of(args.skill)
        skills = json.load(open(args.others, encoding="utf-8")) + [
            {"name": target, "description": desc}]
        fires = lambda q: ask_choice(skills, q) == target
    else:
        fires = lambda q: ask(desc, q) is True

    fp = [q for q in near if fires(q)]
    misses = [q for q in positives if not fires(q)]
    recall = (len(positives) - len(misses)) / len(positives) if positives else 1.0

    print("check_routing (live): %s" % os.path.basename(args.skill.rstrip("/")))
    print("  positives %d, recall %.2f" % (len(positives), recall))
    print("  near-misses %d, false positives %d" % (len(near), len(fp)))
    for q in fp:
        print("  FAIL false positive (near-miss fired): %r" % q)
    for q in misses:
        print("  FAIL missed positive: %r" % q)
    failed = bool(fp) or bool(misses)
    print("  RESULT: %s" % ("FAIL" if failed else "PASS"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
