# The eight blocks in detail

Pacing: one block at a time; where a block has sub-steps, take one per turn. Between turns the state
must be readable from `AGENT.md` alone, so a later session can pick the work up cold. Every block ends
with the housekeeping pass (see `SKILL.md`).

## Inputs and outputs

Each block has a defined input, role and output. Reuse or generalise a block before writing a new one.

| Block | Input | Role | Output |
| ----- | ----- | ---- | ------ |
| Survey | corpus + job | scan-first admission; scaffold | source inventory, `AGENT.md`, scan verdicts |
| Baseline | target tasks | show the failure | verbatim baseline failures |
| Mine | one source | full-text read; rate each rule | `research-reports/NN_<name>.md` |
| Merge | all reports + job | de-dupe, resolve, cut | consolidated rule set + conflict log |
| Design | merged rules + baseline | settle shape and budget | plan + blueprint |
| Build | blueprint | write the skill | `deliverables/<skill>/` |
| Prove | skill + target tasks | behavioural + routing gate; cost | gate results |
| Ship | proven skill | install, prove, archive | installed skill + `diff` proof |

## The hunt list (used by every scrutiny pass)

A scrutiny pass is never only for dropped items. Hunt, in order:

- **Dropped**: a rule from a source silently lost in the merge or the build.
- **Two homes**: the same rule stated in two places.
- **Conflation**: two distinct ideas fused into one rule.
- **Overstated evidence**: a claim ("four sources support this") the reports do not back.
- **Miscategorisation**: a rule filed under the wrong heading.
- **Assumed transfer**: a rule that is code- or domain-shaped, wrongly assumed to carry over.
- **Opinion as rule**: a source's preference dressed as a rule, or an unsafe rule smuggled in.

Every pass reports what it found, or states plainly that the artefact has converged and further
passes are diminishing returns.

## Block 1: Survey

Create the project folder and its `AGENT.md` (template in `project.md`). Record the source list with
exact URLs and the report filename for each. Nothing else yet.

## Block 2: Baseline (the RED gate)

Write 2 or 3 target prompts a real user would give for the job. Run `python3 scripts/check_behaviour.py --without-only --rubric <rubric.json>`: it answers each prompt with no skill present and saves the answers. Read them and record verbatim what each got wrong and what it rationalised. The script makes one-shot calls, not agent runs; for a job that needs tools, also run a fresh agent by hand. The failures become the skill's test scenarios, the keyword sources for
its description, and the specific behaviours the body must counter. If nothing fails, stop: the base
agent already handles the task and a skill is duplicate weight. Record the finding.

## Block 3: Mine (one source per turn)

For each source, in order:

- **a. Scan.** Run the scanner and admit only what it clears (see `security.md`). Record the verdict.
- **b. Read in full.** Fetch the raw text, confirm its size, and read it. An extractor truncates
  long files mid-document and the loss is invisible later.
- **c. Report.** `research-reports/NN_<name>_<source>.md`: purpose, structure, the complete list of
  principles / processes / rules, each with a **quality rating** (evidenced and specific, or generic
  filler). Note techniques worth stealing and the overlap with other sources.

Depth here is what makes the later merge real. A shallow per-source report makes a shallow skill.

## Block 4: Merge

One report across all source reports. De-duplicate intelligently: where two items are similar and one
carries extra context, fold that context into the consolidated version. Where two conflict, weigh the
evidence, pick one, and say why. The precedence list in `mining.md` settles most conflicts.

Then one full adversarial pass over the summary report, against **the hunt list**. Fix the report.

## Block 5: Design

The plan first: the blocks the skill will have, what each carries, the size budget against any
baseline, and what is cut or demoted. High level only, no component detail yet. For each candidate
block, note what it adds over the **base agent** (the model plus its standing rules).

Vet every proposed decision against the build principles; for each, name an alternative and weigh it.
Revise. This is where over-split rules collapse and weak ones demote.

Then populate `deliverables/<skill>/` with scaffolding only (frontmatter and empty section headings),
and write the blueprint report: every component, its sub-components and sub-sub-components, as
bullets, tables or lists. One full pass over every bullet against **the hunt list**; revise.

## Block 6: Build

One component per turn. Write the component, scrutinise it, confirm it is consistent with everything
built before it, revise if needed, then stop. Loop until every component is built. Then one full pass
over the whole structure and each part, vetted against the principles, the plan, the blueprint, and
**the hunt list**; revise. If that pass changed anything, re-review and test those specific changes.

## Block 7: Prove

The behavioural gate, run as a script (`scripts/check_behaviour.py`), plus the routing gate
(`scripts/check_routing.py`) and the artifact gate (`scripts/check_skill.py`). The behavioural gate
is the one that matters: the skill must beat the no-skill arm on the target tasks. Detail, the
failure-form table, and the null-result rules are in `proving.md`. A rule is cut only on evidence,
and never on a single blind test.

## Block 8: Ship

- **Install** the skill only (never the project reports).
- **Prove the pair:** `diff -rq deliverables/<skill> ~/.hermes/skills/<category>/<skill>` must be
  silent. Verify the skill loads.
- **Archive** the predecessor; never delete it.

## What each report holds

- **Per-source report:** purpose; structure; the rules table with quality ratings; techniques worth
  stealing; overlap with other sources; gaps.
- **Consolidation:** merged principles grouped by concern; a conflict table (positions, winner, why);
  techniques carried forward; what is deliberately dropped and why.
- **Plan:** the blocks; what the hot path carries; what depth lives in `references/`; the size budget;
  what is cut; alternatives weighed.
- **Blueprint:** every component and sub-component with specs, each tracing to a consolidated finding.

## Variant: replacing an existing skill

When the corpus is meant to replace a live skill, add a **gap diff** before the plan: map every rule
in the baseline skill to the consolidated list with a verdict (covered / merge / demote / keep / cut).
The rebuilt hot path should end up smaller than the baseline. Then archive the baseline at install;
never delete it.
