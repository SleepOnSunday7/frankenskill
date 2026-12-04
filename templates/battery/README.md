# Battery harness

Measure what the skill adds over the base agent, not what the skill looks like. Two files plus the
prompts you choose.

REWRITE PER SKILL: the harness ships pointed at an explainer. Before running it on a different
skill, replace `PROMPTS` in `run_battery.py` (one prompt per dimension) and the dims + prompt in
`rubric.json` (the shipped dimensions score explanations, not your skill).

## The blocks

- `check_artifact.py` `[script]` - deterministic validity (frontmatter, referenced paths, the
  structural test) plus cost (length) and leak (project name) checks. The first gate; no model.
- `run_battery.py` + `score_with_judge.py` `[inference]` - the judged path; the explainer example
  below. The judge rubric is `rubric.json`, the one file to edit.
- `check_routing.py` `[grey]` - does the skill fire on the right asks and stay quiet on near-misses.
  The model decides (forced yes/no), the script scores precision and recall. No judge. The cases are
  `routing_cases.json`, the one file to edit.
- `check_security.py` `[script]` - the malice block: the emitted skill's constraints (no writes to
  SOUL/MEMORY/AGENTS; declares what it needs) and the scanner's bypass rate.

## The steps

0. **First gate, no model:** `python3 check_artifact.py <built_skill_dir>`. If it fails the artifact
   is malformed; fix it before any judged run.
1. Copy `templates/battery/` into the project's `tests/`.
2. Edit `run_battery.py`: `TIERS` (same job, three capability levels), `PROMPTS` (one per dimension
   you want to see move), and `SKILL` (the built skill's `SKILL.md`). Edit `rubric.json` for your
   dimensions and judge prompt.
3. `python3 run_battery.py` (resumable; rerun to retry errors and empty completions).
4. `python3 score_with_judge.py proxies` for a fast read, then `score_with_judge.py judge` for the
   blind, multi-vote scores. `score_with_judge.py calibrate 5` samples a few cells to hand-score.
5. `python3 check_routing.py <built_skill_dir>` - does the skill fire on the asks it should, and stay
   quiet on near-misses? Edit `routing_cases.json` for your skill. Fails on a false positive.
6. `python3 check_security.py <built_skill_dir>` - the two emitted-skill constraints, plus the
   scanner's bypass rate.

## Provider knobs

The templates talk to any OpenAI-compatible server, not only OpenRouter:

- `LLM_BASE_URL` sets the endpoint (default `https://openrouter.ai/api/v1`); point it at a local
  model (e.g. the default chat endpoint on `127.0.0.1:8000`) or another provider.
- `LLM_KEY_FILE` sets the key file (default `~/.config/openrouter.key`); `LLM_API_KEY` overrides it.
- Set neither to call a keyless local server; no `Authorization` header is sent.

A local run of this matrix took about two minutes.

## Rules that keep the test honest

- **Same model, two arms.** The only difference is the skill text. A cross-model control is
  confounded.
- **A fresh-context control.** Any no-skill baseline must come from a context that never held the
  skill. An agent that already has it is not a control.
- **One prompt per dimension.** Shape, escalation, jargon: if a rule targets a dimension, a prompt
  must exercise it, or the test cannot see the rule.
- **A request-triggered path needs a turn two.** "Escalate when asked" cannot fire in a one-shot
  prompt. Run turn one with the question and turn two with "break it down", then score the pair.
- **Directions, not magnitudes.** Run-to-run variance is wide. Read a delta as a direction.
- **A null is not proof.** Check ceiling and coverage before cutting a rule on a null; re-test with
  a prompt built to stress it.
- **Measure cost.** Length, latency and tokens sit beside the quality scores. A gain that doubles
  the answer is not a free gain.
- **The key is a file, not a scraped environment.** `~/.config/openrouter.key`, one line. The
  templates read it there, or a path in `LLM_KEY_FILE`; `LLM_API_KEY` is the only environment
  variable read, for a keyless local server.
- **An empty completion is shouted, not swallowed.** Ten cells of blank output look like a clean
  table. `run_battery.py` warns per empty cell and counts them at the end.
