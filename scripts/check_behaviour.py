#!/usr/bin/env python3
"""Behavioural gate: does the skill beat the no-skill arm on the target tasks?

Runs every target prompt with and without the skill, scores the pairs blind, and
computes the per-dimension difference. The gate passes only when the skill does
not lose on any dimension and wins on at least one.

    LLM_BASE_URL=http://127.0.0.1:8000/v1 LLM_MODEL=qwen \
        python3 check_behaviour.py --skill /path/to/skill --rubric rubric.json

The with-arm loads the skill the way the agent loads it: the description and the
SKILL.md body (the on-trigger layer). It deliberately does not inline the
references, because a one-shot completion cannot exercise the on-demand layer,
and inflating the with-arm would bias the comparison.

An empty completion is never data. A reasoning model returns an empty `content`
with its text in `reasoning_content` and `finish_reason: length` when it runs out
of tokens; this harness retries once with a larger cap, then shouts rather than
scoring a blank. Judge cells that fail to parse are counted and reported, never
averaged away as a tie.

Exit code is non-zero when the gate fails.

    --fake   substitutes a stub model, so the harness itself can be tested with
             no endpoint (set FAKE_BETTER=without to watch the gate fail).
"""

import argparse
import json
import os
import random
import re
import statistics
import sys
import tempfile
import urllib.request

LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "http://127.0.0.1:8000/v1")
LLM_MODEL = os.environ.get("LLM_MODEL", "local-model")
API_KEY = os.environ.get("LLM_API_KEY", "not-needed")
MAX_TOKENS = int(os.environ.get("LLM_MAX_TOKENS", "12000"))
VOTES = int(os.environ.get("JUDGE_VOTES", "3"))
JUDGE_BASE_URL = os.environ.get("JUDGE_BASE_URL", LLM_BASE_URL)
JUDGE_MODEL = os.environ.get("JUDGE_MODEL", LLM_MODEL)

JUDGE_TEMPLATE = """You are a blind evaluator. Two answers to the same task are shown,
A and B, in random order. You do not know which system produced which.

TASK:
__TASK__

DIMENSIONS (score each for BOTH answers, 1 to 5):
__DIMS__

ANSWER A:
__A__

ANSWER B:
__B__

Return ONLY the JSON object, nothing else, no code fences:
{"dimensions": {"<dimension>": {"A": <int 1-5>, "B": <int 1-5>}},
 "winner": "A" | "B" | "tie"}"""


PLACEHOLDER = re.compile(r"<(?:[a-z]|[a-z][^<>\n]*\s[^<>\n]*)>")


def placeholders(strings):
    """Return the strings that still hold template text such as <the job>."""
    return [s for s in strings if PLACEHOLDER.search(s)]


def build_judge_prompt(task, dims, a, b):
    """Fill the judge template in one pass, so answer text cannot alter other slots."""
    values = {"__TASK__": task, "__DIMS__": "\n".join("- " + d for d in dims),
              "__A__": a, "__B__": b}
    return re.sub(r"__(TASK|DIMS|A|B)__", lambda m: values[m.group(0)], JUDGE_TEMPLATE)


def read_skill(skill_dir):
    """The on-trigger layer only: frontmatter description plus the body."""
    text = open(os.path.join(skill_dir, "SKILL.md"), encoding="utf-8").read()
    desc, body = "", text
    if text.startswith("---") and "\n---\n" in text:
        front, body = text[3:].split("\n---\n", 1)
        m = re.search(r"^description:\s*(.+)$", front, re.M)
        if m:
            desc = m.group(1).strip().strip('"').strip("'")
    body = body.strip()
    return ("Skill description: %s\n\n%s" % (desc, body)) if desc else body


def _post(base_url, payload):
    """Return (content, finish_reason)."""
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions", data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + API_KEY})
    with urllib.request.urlopen(req, timeout=300) as resp:
        choice = json.loads(resp.read())["choices"][0]
    return (choice["message"].get("content") or "", choice.get("finish_reason") or "")


def _gen(base_url, model, messages, tag):
    """One completion, retried once with a bigger cap if it ran out of tokens."""
    payload = {"model": model, "max_tokens": MAX_TOKENS, "temperature": 0.0, "messages": messages}
    content, fr = _post(base_url, payload)
    if not content and fr in ("length", "max_tokens"):
        payload["max_tokens"] = MAX_TOKENS * 3
        content, fr = _post(base_url, payload)
    if not content:
        print("WARNING: empty completion (%s, finish_reason=%s, max_tokens=%d): a reasoning "
              "model may be spending the budget thinking; raise LLM_MAX_TOKENS"
              % (tag, fr or "?", payload["max_tokens"]), file=sys.stderr)
    return content.strip()


def chat(system, user):
    return _gen(LLM_BASE_URL, LLM_MODEL,
                [{"role": "system", "content": system}, {"role": "user", "content": user}], "arm")


def judge(prompt):
    return _gen(JUDGE_BASE_URL, JUDGE_MODEL, [{"role": "user", "content": prompt}], "judge")


def parse_json(text):
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else t
        t = t.rsplit("```", 1)[0]
    s, e = t.find("{"), t.rfind("}")
    if s == -1 or e == -1:
        return None
    try:
        return json.loads(t[s:e + 1])
    except json.JSONDecodeError:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill")
    ap.add_argument("--rubric", required=True,
                    help="your rubric JSON: a filled-in copy of templates/rubric.json")
    ap.add_argument("--runs", type=int, default=1, help="runs per prompt; use 3 for a discipline skill")
    ap.add_argument("--tolerance", type=float, default=0.0,
                    help="allowed loss per dimension before the gate fails")
    ap.add_argument("--out", default=os.path.join(tempfile.gettempdir(), "behaviour-results.json"),
                    help="write the run here; never inside the skill directory")
    ap.add_argument("--fake", action="store_true", help="stub the model (test the harness)")
    ap.add_argument("--without-only", action="store_true", help="baseline: run only the no-skill arm and save the answers; no judge, no gate")
    args = ap.parse_args()
    if not args.skill and not args.without_only:
        ap.error("--skill is required unless --without-only is set")

    if not args.fake and not args.without_only and JUDGE_MODEL == LLM_MODEL and JUDGE_BASE_URL == LLM_BASE_URL:
        print("WARNING: the judge is the same model as the arms; set JUDGE_MODEL and "
              "JUDGE_BASE_URL to a different model family to reduce self-preference.",
              file=sys.stderr)

    rubric = json.load(open(args.rubric, encoding="utf-8"))
    dims, prompts = rubric["dims"], rubric["prompts"]
    left = placeholders([p["prompt"] for p in prompts])
    if left:
        print("error: %s still holds template placeholders; replace every <...> with real "
              "text: %s" % (args.rubric, "; ".join(repr(s) for s in left)), file=sys.stderr)
        return 2
    sys_without = "You are an assistant."
    run_arm = (lambda s, u: _fake_arm(s, u)) if args.fake else chat

    if args.without_only:
        cells = [{"id": p["id"], "prompt": p["prompt"], "run": r,
                  "without": run_arm(sys_without, p["prompt"])}
                 for p in prompts for r in range(1, args.runs + 1)]
        json.dump({"mode": "baseline", "cells": cells},
                  open(args.out, "w", encoding="utf-8"), indent=2)
        print("check_behaviour: baseline saved to %s (%d answers); read them for "
              "failures. No gate is applied." % (args.out, len(cells)))
        return 0

    body = read_skill(args.skill)
    sys_with = "You are an assistant. A skill is available; follow it.\n\n" + body

    empties, cells = 0, []
    for p in prompts:
        for run in range(1, args.runs + 1):
            outs = {}
            for arm, system in (("with", sys_with), ("without", sys_without)):
                out = run_arm(system, p["prompt"])
                if not out:
                    empties += 1
                outs[arm] = out
            cells.append({"id": p["id"], "prompt": p["prompt"], "run": run, **outs})

    rng = random.Random(0)
    with_scores = {d: [] for d in dims}
    without_scores = {d: [] for d in dims}
    splits = judge_fail = pair_wins = pair_losses = pair_ties = 0
    for c in cells:
        w, wo = c["with"], c["without"]
        if not w or not wo:
            continue
        flip = rng.random() < 0.5
        a, b = (wo, w) if flip else (w, wo)
        a_is_with = not flip
        votes = []
        for _ in range(VOTES):
            if args.fake:
                v = _fake_verdict(dims, a_is_with)
            else:
                v = parse_json(judge(build_judge_prompt(c["prompt"], dims, a, b)))
            if not v:
                judge_fail += 1
                continue
            votes.append(v.get("winner"))
            for d in dims:
                cell = v.get("dimensions", {}).get(d)
                if cell:
                    with_scores[d].append(cell["A"] if a_is_with else cell["B"])
                    without_scores[d].append(cell["B"] if a_is_with else cell["A"])
        if len(set(votes)) > 1:
            splits += 1
        if votes:
            w = sum(1 for v in votes if v == ("A" if a_is_with else "B"))
            o = sum(1 for v in votes if v == ("B" if a_is_with else "A"))
            if w > o:
                pair_wins += 1
            elif o > w:
                pair_losses += 1
            else:
                pair_ties += 1

    deltas = {d: round(_mean(with_scores[d]) - _mean(without_scores[d]), 2) for d in dims}
    report = {"skill": args.skill, "dims": dims, "deltas": deltas,
              "with_mean": {d: _round(with_scores[d]) for d in dims},
              "without_mean": {d: _round(without_scores[d]) for d in dims},
              "with_sd": {d: _sd(with_scores[d]) for d in dims},
              "without_sd": {d: _sd(without_scores[d]) for d in dims},
              "pairs": {"won": pair_wins, "lost": pair_losses, "tied": pair_ties},
              "cells": cells, "split_cells": splits, "empty_cells": empties,
              "judge_parse_failures": judge_fail}
    json.dump(report, open(args.out, "w", encoding="utf-8"), indent=2)

    scored = any(with_scores[d] for d in dims)
    overall = round(statistics.mean(deltas.values()), 2) if deltas else 0.0
    passed, reason = gate(deltas, scored, args.tolerance)

    print("check_behaviour: %s" % os.path.basename(args.skill.rstrip("/")))
    print("  %-52s %8s" % ("dimension (with - without)", "delta"))
    for d in dims:
        print("  %-52s %+8.2f" % (d[:52], deltas[d]))
    print("  overall mean delta %+0.2f   split cells %d   empty cells %d   judge parse fails %d"
          % (overall, splits, empties, judge_fail))
    print("  pairs won %d, lost %d, tied %d (majority vote per pair)" % (pair_wins, pair_losses, pair_ties))
    print("  RESULT: PASS" if passed else "  RESULT: FAIL (%s)" % reason)
    return 0 if passed else 1


def gate(deltas, scored, tolerance):
    """Return (passed, reason): no dimension loses by more than tolerance, and one wins."""
    if not scored:
        return False, ("judge produced no parseable verdicts; raise LLM_MAX_TOKENS "
                       "or use a judge from a different model family")
    loses = [d for d, v in deltas.items() if v < -tolerance]
    if loses:
        return False, "loses on: " + ", ".join(loses)
    if not any(v > 0 for v in deltas.values()):
        return False, "no win: the skill does not beat the no-skill arm on any dimension"
    return True, ""


def _mean(xs):
    return statistics.mean(xs) if xs else 0.0


def _sd(xs):
    return round(statistics.stdev(xs), 2) if len(xs) > 1 else None


def _round(xs):
    return round(statistics.mean(xs), 2) if xs else None


def _fake_arm(system, user):
    arm = "with" if "skill is available" in system else "without"
    return "ANSWER[%s]" % arm


def _fake_verdict(dims, a_is_with):
    better = os.environ.get("FAKE_BETTER", "with")
    w_sc, o_sc = (5, 2) if better == "with" else (2, 5)
    with_wins = better == "with"
    return {"dimensions": {d: {"A": (w_sc if a_is_with else o_sc),
                               "B": (o_sc if a_is_with else w_sc)} for d in dims},
            "winner": "A" if (a_is_with == with_wins) else "B"}


if __name__ == "__main__":
    sys.exit(main())
