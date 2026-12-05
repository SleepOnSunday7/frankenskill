# Authoring the skill

## Progressive disclosure: three layers

| Layer | Holds | Costs |
| ----- | ----- | ----- |
| always-loaded | frontmatter `name` + `description` | every turn, in every session |
| on-trigger | the `SKILL.md` body | every activation |
| on-demand | `references/`, `scripts/`, `templates/` | only when read |

The description is resident on every message, whether or not the skill ever fires. Keep it to one
short sentence. Everything that is not needed on every activation moves behind a pointer, or is cut.

## The body budget

Keep the body **under 500 lines and under 3000 words**. Prefer removing or consolidating over adding.
When the body approaches the limit, add a layer of hierarchy: pull dense sections into `references/`
and replace each with a one-line pointer.

## KEEP / CUT / MOVE, applied while writing

Classify every section as you write it, and keep a manifest of the classification. The manifest is the
loss-prevention record: nothing is verified as preserved except through it.

| Disposition | Means |
| ----------- | ----- |
| **KEEP** | needed on every activation; stays in the body |
| **CUT** | deleted; the model already knows it, or it changes no behaviour |
| **MOVE** | relocated to `references/`, `scripts/` or `templates/`, behind a pointer |

Rules for a MOVE:

- The moved material is **self-contained**: a reader arriving with only the pointer's context can act
  on it.
- The pointer is **conditional**, not bare. "Read `references/errors.md` when the API returns a
  non-200", never "see `references/errors.md`". A bare pointer is relocation, not disclosure.
- References stay **one level deep**. A reference that points at another reference is a chain: inline
  it or promote it to a sibling.
- A reference over 300 lines opens with a one-line contents map.

## Degrees of freedom: match latitude to the step

Think of the reader exploring a path. A narrow bridge with cliffs needs guardrails; an open field
allows many routes. Freedom should decrease as you move from thinking to acting.

- **High (prose, heuristics).** Use for analysis, decisions, recommendations. Several approaches are
  valid and context decides.
- **Medium (parameterised steps).** Use for generation and structure, where the pattern matters but
  the details vary.
- **Low (exact scripts, commands).** Use for validation, filesystem changes and any step where errors
  are costly. Validation must be deterministic.

Common mistakes: low freedom everywhere makes a brittle skill; high freedom everywhere makes it
inconsistent; validation left at medium freedom is not validation.

## Match the tool to the task's shape

- **Script:** fixed inputs, fixed logic, fixed outputs, run often.
- **Inference:** variable inputs, subjective rules, variable outputs.
- **Grey zone:** constrain the model (schema, template, multiple choice) or parameterise the script.
  Stop when the constraints cost more than they save.

Wrong-shape signals: a script piling up conditionals; an agent piling up validation and long
reasoning chains. Move the decision to the other side of the line when you see them.

## Description craft

The `description` is the trigger. Rules:

- **One short sentence.** On Hermes the skill index truncates the tail past roughly 60 characters, so
  the trigger phrase must land in the first ~57. Lead with the verb, and end with a period.
- **Trigger conditions only, no workflow summary.** Agents follow a summary in the description and
  skip the body. Say *when* to use it, not *how*.
- **Negative triggers: put them where the runtime's length cap allows.** Hermes caps the description
  at ~60 characters, so its "not for" cases live in `## When to use`. On a runtime with a longer cap
  (Claude Code lists to 250 characters before truncating tail-first), append a short negative clause
  naming 2 or 3 adjacent domains, written as one continued sentence. Either way, name the near-misses
  somewhere: over-triggering is silent, because a skill that fires on a near-miss still returns an
  answer.
- **One trigger per branch.** Two phrasings of the same branch is that branch written twice.

## Bundle the script, don't reinvent it

Watch the runs: if every attempt writes the same helper (to parse a file, to build a chart), the
skill should ship it once under `scripts/` and tell the agent to use it. Every bundled script must
print **what went wrong, which input caused it, and how to fix it** before it exits. A bare `exit 1`
is a dead end for the agent that just ran it.

## Writing style

Prefer the imperative. Explain *why* a rule matters rather than shouting it in capitals: a model that
understands the reason generalises, one given a rigid rule does not. In procedures, write one action
per instruction; state the condition before the conditional action; replace a vague adjective with an
observable check. Choose one name for each concept and reuse it.

## The pruning pass

Before finishing, run one explicit pass to cut duplication, stale sediment, sprawl, and no-op
instructions ("be careful", "use good judgment"). This pass is what most often separates a skill that
is right the first time from one that loops.
