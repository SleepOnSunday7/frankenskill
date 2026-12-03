# Phases in detail

Pacing rule: **one phase per turn**. Between turns the state must be readable from the
`AGENT.md` resume block alone, so any later session can pick the work up cold.

The build runs in four stages: **Mine**, **Design**, **Build**, **Ship**. Every stage ends with
the **housekeeping pass, run twice**; the definition is in `SKILL.md`.

## The hunt list (used by every scrutiny pass)

A scrutiny pass is never only for dropped items. Hunt, in order:

- **Dropped** - a rule from a source silently lost in the merge or the rebuild.
- **Two homes** - the same rule stated in two places.
- **Conflation** - two distinct ideas fused into one rule.
- **Overstated evidence** - a claim ("five sources support this") the reports do not back.
- **Miscategorisation** - a rule filed under the wrong heading.
- **Assumed transfer** - a rule that is code- or domain-shaped, wrongly assumed to carry over.
- **Opinion as rule** - a source's preference dressed as a rule; an unsafe rule smuggled in.

Every pass reports what it found, or states plainly that the artefact has converged and further
passes are diminishing returns.

## Stage: Mine

### Phase 1 - Scaffold

Create the project folder and its `AGENT.md` (template in `project-shape.md`). Record the
source list with exact URLs and the report filename for each. Nothing else yet.

### Phase 2 - Mine each source (one source per turn)

For each source, in order:

- **a. High-level scan.** Frontmatter, headings, structure, the shape of the thing. Take in
  the essentials.
- **b. Deep read.** A second turn on the parts skipped in (a), scrutinised. Read the full
  content, not just the headings.
- **c. Report.** `research-reports/NN_<name>_<source>.md`: purpose, structure, the complete
  list of principles / processes / rules, each with a **quality rating** (how strong is this
  rule: evidenced and specific, or generic filler?). Note techniques worth stealing and the
  overlap with other sources.

Depth here is what makes the later merge real. A shallow per-source report makes a shallow
skill.

**Fetch the full text, not a rendered extract.** Rendering layers and web extractors truncate long
files mid-document; fetch the raw source (for GitHub, `curl` the `raw.githubusercontent.com` path)
and confirm its size with `wc -lc` before reading. A silently truncated source loses exactly the
rules you are mining, and the loss is invisible in the output.

### Phase 3 - Consolidate

One report across all source reports. De-duplicate intelligently: where two items are similar
and one carries extra context, fold that context into the consolidated version. Where two
conflict, look at the evidence and context, use judgement, pick one, and say why. A quick web
search (GitHub, Stack Overflow, a community thread) is allowed when context is thin. Bother
the user only on a genuine toss-up.

### Phase 4 - Scrutinise the consolidation

One full adversarial pass over the summary report, against **the hunt list**. Fix the report.

*Housekeeping, twice.*

## Stage: Design

### Phase 5 - General plan

The shape the new skill should take: which blocks it has, what each carries, the size budget
against any baseline, and what is cut or demoted. High level only, no component detail yet.

For each candidate block, note what it adds over the **base agent** (the model plus its standing
rules); how that is measured is phase 12.

### Phase 6 - Scrutinise the plan

Vet every proposed decision against the build principles and instinct. For each decision, name
an alternative and weigh it against the criteria. Revise the plan. This is where over-split
rules collapse and weak ones demote.

### Phase 7 - Skeleton + blueprint

Populate `deliverables/<skill>/` with scaffolding only: frontmatter and empty section headings.
Then write the blueprint report: every component, its sub-components and sub-sub-components with
specs, as bullets / tables / lists.

### Phase 8 - Scrutinise the blueprint

One full pass over every bullet, against **the hunt list**: does it serve a criterion? Is it
consistent with the general plan? Revise the blueprint.

*Housekeeping, twice.*

## Stage: Build

### Phase 9 - Build V1, block by block

One block per turn. Build the block, scrutinise it, confirm it is consistent with everything
built before it, revise if needed, then stop. Loop until all blocks are built.

### Phase 10 - Scrutinise V1

One full pass over the whole structure and each block, vetted against the principles, instinct,
the general plan, the blueprint, and **the hunt list**. Revise the output.

### Phase 11 - Scrutinise the revisions

If phase 10 changed anything, re-review and test those specific changes.

*Housekeeping, twice.*

## Stage: Ship

### Phase 12 - Test and lint

Lint the skill (commands in `SKILL.md`'s Verification section). Tests live outside the skill
directory (in `builder-logs/` or a project `tests/`), never inside `deliverables/`. Templates in
`templates/`. Three levels, cheapest first:

- **Structural test (always).** Frontmatter fields, the section names, no em dash, no builder
  vocabulary.
- **End to end (always).** Exercise the skill on a real case and check it against its own quality
  tests.
- **Battery (required before you cut a rule).** The same prompts with and without the skill,
  across model tiers, scored blind on the dimensions the rules are meant to move.

#### Measure marginal value

Measure what the skill adds over the **base agent** and its standing rules, not the skill alone.
Tone, brevity and honesty come from the agent; a rule the base already follows is not worth paying
for.

#### Prove each rule before cutting it

- Keep a rule only if it moves a dimension. A rule that moves nothing on two batteries is a
  thinning candidate.
- **A null is not proof of a dead rule.** Before cutting, check the dimension is not already at
  ceiling, that the prompts stress the rule, and that a request-triggered behaviour was given a
  turn two; re-test before judging.
- **Match the test to the design.** A request-triggered path ("escalate when asked") cannot be seen
  in a one-shot prompt.
- **Hunt artifacts that bias the result.** A token cap truncates the longer on-arm answers and
  scores them down; a judge that returns no content silently drops cells; a control produced by an
  agent that already has the skill in context is not a control; arms on different models are
  confounded.
- **Measure cost too.** Length, latency, tokens. A gain that doubles the answer is not a free gain.

### Phase 13 - Install

Copy the **skill only** into `~/.hermes/skills/<category>/<skill>/`. Prove the pair matches
with `diff -rq` (must be silent). Verify it loads. Never delete the previous version; archive it.

*Housekeeping, twice.*

## Variant - replacing an existing skill

When the corpus is meant to replace a live skill, add a **gap diff** before the plan: map every
rule in the baseline skill to the consolidated list with a verdict (covered / merge / demote /
keep / cut). The rebuilt hot path should end up smaller than the baseline.
