# Frankenskill

A skill for building **one skill from a corpus of many**, and proving by behaviour that it works.

Give it a set of existing skills or repos that all attempt the same job (say, the ten best skills
that try to do X). It reads what each one knows, merges the useful rules, drops the rest, settles the
shape top-down, and writes one thinner skill. Before it ships, a fresh agent must do **better with the
skill than without it**; that behavioural difference is the gate, not how good the text reads.

It is behaviour-first: a skill is a behaviour that changed,
not a document that reads well.

## What it does

The build runs as **eight blocks**:

1. **Survey**: scaffold the project; record the sources.
2. **Baseline (RED)**: run a fresh agent on the target tasks with no skill; capture what it gets wrong. No failure, no skill.
3. **Mine**: per source: scan it, read it in full, write one report rating every rule.
4. **Merge**: consolidate: de-duplicate, settle conflicts by precedence, cut.
5. **Design**: the plan (shape, size budget, what is cut), then the component blueprint.
6. **Build**: write the skill one component per turn: a thin hot path, depth in `references/`.
7. **Prove**: the gate: the skill must beat the no-skill arm, and its routing must be clean.
8. **Ship**: install the skill only, prove the copy matches, archive the predecessor.

## The gates (shipped as scripts)

| Gate | Script | Fails when |
| ---- | ------ | ---------- |
| Artifact | `scripts/check_skill.py` | frontmatter, size, provenance, or a missing reference path |
| Routing | `scripts/check_routing.py` | a near-miss fires (a false positive) |
| Behaviour | `scripts/check_behaviour.py` | the skill does not beat the no-skill arm |
| Corpus scan | `scripts/scan_corpus.py` | a source reads as unsafe; `--probes` reports the bypass rate |

## Install

Copy this folder into your agent's skills directory, for example:

```
~/.hermes/skills/software-development/franken-skill/
```

Nothing else is required; the scripts use only the Python standard library. The behavioural gate
needs a model endpoint (set `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`).

### Other runtimes

The paths, the `scan_skill` step and the 60-character description cap are Hermes-specific. On Claude.ai, a skill is added by uploading a zip of its folder, so Block 8's copy-and-diff check does not apply: zip `deliverables/<skill>/`, upload it, and confirm the skill is listed. On Claude Code, skills live in `~/.claude/skills/<skill>/` and descriptions can run to about 250 characters.

## Notes

I'm not technical. This is an attempt to apply some of the principles I've been learning, and I'll keep
improving it as my understanding evolves. Suggestions and feedback welcome.

MIT licensed.
