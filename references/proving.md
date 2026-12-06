# Proving the skill by behaviour

The organising claim: a skill is a behaviour that changed. Every gate here is falsifiable: it compares
observed agent behaviour with and without the skill, or checks a mechanical property. Nothing here is
self-scored.

## The three gates (cheapest first)

| Gate | Script | Deterministic | Fails when |
| ---- | ------ | ------------- | ---------- |
| Artifact | `scripts/check_skill.py` | yes | frontmatter, sections, budget, provenance, identity-file write, or a missing reference path |
| Routing | `scripts/check_routing.py` | static: yes; live: needs a model | a near-miss fires (false positive), or a positive is missed |
| Behaviour | `scripts/check_behaviour.py` | needs a model | the skill does not beat the no-skill arm on the rubric |

Static routing mode is a keyword lint that never fails; only `--live` is the routing gate. With `--others <file>` (a JSON list of name and description for the other installed skills), `--live` asks the model to pick one skill or none, which is closer to real routing.

Run the artifact gate first. If the artifact is malformed, stop; no judge should run. The behaviour
gate is the one that decides whether the skill ships.

## 1. Write the eval set before you can see the output

An eval written after you have seen the build measures nothing. Write 3 to 6 realistic prompts for the
job first, each with:

- `prompt`: the exact task a real user would give.
- `expected`: what a good answer does (checked on a live run).
- `kind`: `happy-path`, `edge`, or `negative-trigger`.

Copy `templates/rubric.json` and `templates/routing_cases.json` into the project's `builder-logs/`,
fill in prompts, positive and near_miss, and pass the copies with `--rubric` and `--cases`. Both
scripts refuse a file that still holds <...> placeholders.

## 2. Baseline gate (RED), before design

Run a fresh agent on the target prompts with no skill present. Record verbatim what it did wrong.
Those failures are the skill's test scenarios and the behaviours the body must counter. No failure
observed means no skill is needed. `check_behaviour.py --without-only` runs this arm and saves the answers.

## 3. Match the guidance form to the failure

Classify what the baseline showed before you write the body:

| Baseline failure | Right form | Wrong form |
| ---------------- | ---------- | ---------- |
| Knows the rule, skips it under pressure | Prohibition + a rationalisation table + a red-flags list | Soft "prefer/consider" guidance |
| Complies, but the output has the wrong shape | A positive recipe: state what the output *is*, parts in order | A prohibition list (measurably backfires on shaping) |
| Omits a required element | A structural REQUIRED slot in a template it fills | A prose reminder |
| Behaviour should depend on a condition | A conditional keyed to an observable predicate | An unconditional rule with exception clauses |

Do not add nuance clauses ("don't X unless it matters"): they reopen negotiation. Express real
exceptions as their own conditionals on observable predicates.

## 4. Execution gate (GREEN)

`check_behaviour.py` runs every target prompt with the skill and without it, in the same turn, one
run per prompt (three for a discipline skill), then scores the pairs blind. The gate: the with-skill
arm must not lose on any rubric dimension and must win on at least one. `--tolerance` (default 0)
allows a set loss per dimension; raise it only with a recorded reason. The report also gives each
dimension's standard deviation and the pairs won, lost and tied; read them before trusting a small
mean delta. A run that shows a baseline
failure identifies a loophole; fix the body, re-run. Never weaken the scenario to pass.

The with-arm loads the skill the way the agent loads it: the description and the `SKILL.md` body (the
on-trigger layer). A one-shot completion cannot exercise the on-demand `references/` layer, so the
harness does not pretend to. State that limit in the report rather than inflating the with-arm.

## 5. Measure marginal value and cost

Measure what the skill adds over the **base agent** and its standing rules, not the skill alone. Tone,
brevity and honesty come from the base; a rule the base already follows is not worth paying for.
Measure cost too: lines, tokens, latency. A gain that doubles the answer is not a free gain.

## 6. Prove each rule before cutting it

Keep a rule only if it moves a dimension. A rule that moves nothing on two batteries is a thinning
candidate. But:

- **A null is not proof of a dead rule.** Before cutting, check the dimension is not already at
  ceiling, that the prompts actually stress the rule, and that a request-triggered behaviour ("escalate
  when asked") was given a turn two. Re-test before judging.
- **Match the test to the design.** A request-triggered path cannot be seen in a one-shot prompt.

## 7. Hunt artefacts that bias the result

- A token cap truncates the longer on-arm answers and scores them down.
- A judge that returns no content silently drops cells; count cells received against cells sent.
- A control produced by an agent that already has the skill in context is not a control.
- Arms run on different models are confounded.
- A harness that inlines the whole skill for the with-arm measures a different load than the agent
  gets. Load the on-trigger layer only.

## 8. Judge pitfalls

The judge needs a large token budget (a reasoning model spends it thinking and returns nothing). Build
its prompt by substitution, not `.format()`, so JSON braces cannot break it. Treat an empty completion
as retryable, not as data; `check_behaviour.py` shouts on an empty cell rather than scoring it. Judge
each pair several times and flag a split vote rather than hiding it. Use a judge from a different
model family than the arm when you can; the script warns when they match.

## 9. Blind A/B for an improvement

Keep the old version. Run the same scenarios against old and new. Give the outputs, unlabelled and
order-shuffled, to a fresh judge: "which handled the task better, and why?" Ship the new version only
if it wins or ties on every scenario and wins at least one. A cleaner version that loses a scenario is
a regression.
