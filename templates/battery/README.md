# Battery harness

Measure what the skill adds over the base agent, not what the skill looks like. Two files plus the
prompts you choose.

1. Copy `templates/battery/` into the project's `tests/`.
2. Edit `run.py`: `TIERS` (same job, three capability levels), `PROMPTS` (one per dimension you want
to see move), and `SKILL` (the built skill's `SKILL.md`).
3. `python3 run.py` (resumable; rerun to retry errors and empty completions).
4. `python3 score.py proxies` for a fast read, then `python3 score.py judge` for the blind scores.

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
- **The key is a file, not the environment.** `~/.config/openrouter.key`, one line. The templates read
  it there so nothing scrapes the process environment.
