# Mining and merging

## Reading a source

Mining starts only after a source has passed the corpus safety steps. **Read the full text.** Fetch the
raw source rather than a rendered extract, and confirm its size before reading. Rendering layers
truncate long files mid-document, and the loss is invisible.

## The per-source report

`research-reports/NN_<name>_<source>.md`. The source qualifier keeps two sources that share a name
distinct. Contents:

- **Purpose** and **structure** in a few lines.
- **Rules table**: one row per principle / process / rule, each with a **quality rating**: is it
  evidenced and specific, or generic filler? Judge the rule, not the prose.
- **Techniques worth stealing.**
- **Overlap** with other sources.
- **Gaps**: what a rebuild should fix.

## Consolidating

One report across all source reports. Group the merged rules by concern, not by source.

- **De-duplicate.** Where two items are similar and one carries extra context, fold the context into
  the consolidated version rather than keeping both.
- **One copy per rule.** When two rules say the same thing, keep one and record the merge.
- **Conflict table.** For every real conflict, give the positions, the winner, and a checkable reason.

## Settling conflicts: the precedence list

Read top first; the first line that applies wins.

1. **The user's own words** in the conversation.
2. **The project's own conventions** (its `AGENTS.md`, its config). A rebuilt skill refines a project;
   it never restyles one that already has a system.
3. **Safety, licence and honesty rules** from any source. A merge never weakens one: if a source says
   "never invent a metric", that holds even where another is silent.
4. **The sources in the order the user gave them.**
5. **A rule a mechanical check enforces** beats one it does not. A source that ships a check script
   wins ties.
6. **The more specific rule** beats the general one.
7. **Taste.**

Keep the list short: it is read on every activation of the built skill.

## Licence and originality

The shipped skill is **original text**, written from the blueprint. An idea is adopted and
re-expressed in your own words; borrowed prose is never copied. Attribute ideas to their sources in
the project reports, not in the skill. A source whose licence forbids reuse contributes its idea, not
its text.

## A quick external context is allowed

When context is thin, one web search (a repo, a spec, a community thread) is allowed to settle a
genuine toss-up. Bother the user only on a real toss-up, never on something the evidence settles.
