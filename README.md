# Frankenskill

Franken-skill builds one good skill from a pile of existing ones.

Point it at a set of skills or repos that all attack the same job, say the ten best attempts at X. It
reads each one in full, keeps the rules that earn their place, throws out the rest, settles the shape
before writing, and hands back a single thinner skill. Then it makes that skill prove itself: a plain
agent has to do better with it than without it. How the text reads is beside the point; the test is
whether behaviour changes.

## How it runs

The build runs as eight blocks, in order. Each one feeds the next, so a later session can pick the
work up cold from the project notes.

1. **Survey.** Set up the project folder and write down the sources.
2. **Baseline (RED).** Run a fresh agent on the target tasks with no skill loaded, and record what it
   gets wrong. No failure, no skill; the build stops here.
3. **Mine.** For each source: scan it, read it in full, write one report rating every rule.
4. **Merge.** Combine the reports. Drop duplicates, settle conflicts by precedence, cut what does not
   carry its weight.
5. **Design.** Fix the shape and the size budget first, then the blueprint: what each part holds and
   what gets cut.
6. **Build.** Write the skill one component at a time: a thin hot path, depth pushed down into
   `references/`.
7. **Prove.** Run the gates. The skill has to beat the no-skill arm on the target tasks, and its
   routing has to be clean.
8. **Ship.** Install the skill on its own, check the copy matches the source, and archive the one it
   replaces.

## The gates

Four scripts do the checking. Three of them decide whether the skill is good enough to ship; the
fourth looks at the corpus it was built from.

| Gate | Script | Fails when |
| ---- | ------ | ---------- |
| Artifact | `scripts/check_skill.py` | frontmatter, size, provenance, or a missing reference path |
| Routing | `scripts/check_routing.py` | a near-miss fires (a false positive) |
| Behaviour | `scripts/check_behaviour.py` | the skill does not beat the no-skill arm |
| Corpus scan | `scripts/scan_corpus.py` | a source reads as unsafe; `--probes` reports the bypass rate |

## Install

Copy the folder into your agent's skills directory, for example:

```
~/.hermes/skills/software-development/franken-skill/
```

That is all you need. The scripts run on the Python standard library, with one exception: the
behavioural gate talks to a model, so it wants an endpoint (`LLM_BASE_URL`, `LLM_MODEL`,
`LLM_API_KEY`).

### Other runtimes

The paths, the `scan_skill` step and the 60-character description cap are Hermes-specific. On
Claude.ai you add a skill by uploading a zip of its folder, so the copy-and-diff check in Block 8
does not apply: zip `deliverables/<skill>/`, upload it, and confirm the skill is listed. On Claude
Code, skills live in `~/.claude/skills/<skill>/` and descriptions can run to about 250 characters.

## Notes

I'm not technical. This is an attempt to apply some of the principles I've been learning, and I'll
keep improving it as my understanding evolves. Suggestions and feedback welcome.

MIT licensed.
