# Project shape, install and sync

## Folder

```
<project>/
  AGENT.md            authority file (below)
  README.md           ten-line orientation for a human reader
  research-reports/   one report per source, plus the consolidation
  builder-logs/       plan, blueprint, scrutiny passes, decisions, tests
  deliverables/       THE SKILL: clean room, no builder artifacts ever
```

## The authority file (`AGENT.md`)

The single file a fresh session reads to resume. It carries, in order:

1. **What this project is**: the one skill it emits, and why the work is externalised.
2. **Objectives**: what done means, plus explicit out of scope.
3. **Build criteria and principles**: the pass/fail criteria and the standing principles.
4. **Blocks**: the numbered blocks, so the next session knows where it is.
5. **Directory map and routing**: the folder tree plus a trigger / read / write table.
6. **Sources**: the corpus with exact URLs and each report's filename.
7. **Resume / status**: the current block, what is queued, what is blocked, the date. **Update this at
   the end of every session.**

## Routing table (adapt per project)

| Trigger | Read | Write |
| ------- | ---- | ----- |
| Starting / resuming | `AGENT.md` end block, latest `builder-logs/` entry | `AGENT.md` resume block |
| Mining a source | the mining block | `research-reports/NN_<name>_<source>.md` |
| Consolidating | all `research-reports/` | `builder-logs/` note + the consolidation |
| Decision / scrutiny / dead end | prior `builder-logs/` entries | `builder-logs/YYYY-MM-DD_<topic>.md` |
| Building the skill | the blueprint | **only** files under `deliverables/` |

## Naming

- `-` replaces spaces; `_` separates title sections (`Scene-2_Script_ENGLISH.md`).
- Python file names use underscores (`check_skill.py`), never hyphens, so the module can be imported.
- Dates are `YYYY-MM-DD`.
- Report files: `NN_<name>_<source>.md`. The source qualifier keeps two sources that share a name
  distinct.

## Clean room

Nothing from `research-reports/` or `builder-logs/` is ever copied into `deliverables/`. The skill is
written as original text from the blueprint. The skill directory carries no provenance, no references
back to the build's own rules, no decision logs. Human and test material lives in the project, never
inside the skill.

## Install

Copy the **skill only** (never the project reports) into the skills directory, then prove the pair
matches:

```bash
diff -rq <project>/deliverables/<skill> ~/.hermes/skills/<category>/<skill>
```

Must be silent. Verify the skill loads, for example by opening it as a skill. **Never delete the
previous version; archive it outside the skills tree** (for example
`~/.hermes/skills-archive/<name>-<date>/`), because a `SKILL.md` left anywhere under
`~/.hermes/skills/` is still scanned, and two copies of the same `name` make the loader refuse to
resolve the skill as ambiguous.

## Sync the source and the installed copy

A user-local skill can exist twice: the source under the project's `deliverables/`, and the installed
copy under `~/.hermes/skills/` that actually loads. Nothing syncs them, and another session or the
user can edit the installed copy mid-task.

- **Diff before claiming anything is current.** Run `diff -rq <source> ~/.hermes/skills/<category>/<skill>`
  and quote that as the verification, not the word "installed". A finished skill can sit uninstalled
  in the project while the installed copy is older.
- **On a difference, read the installed side before overwriting it.** Fold anything only the installed
  copy has back into the source, then re-copy. Never `cp -R` over it wholesale, which silently drops
  an edit someone else made.
- **Install by replacing, not overwriting.** Move the existing directory to a dated archive, then copy
  the new tree in. Copying over the top keeps files that no longer exist in the new version, and they
  keep loading.
- **Bump the version before the final copy**, not after, so the installed tree is never stale by one
  edit.
- The loader caches: a skill installed during a session is not visible to `skills_list` / `skill_view`
  until the next session. That is expected, not a failed install.
