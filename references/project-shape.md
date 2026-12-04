# Project shape

## Folder

```
<project>/
  AGENT.md            authority file (below)
  README.md           10-line orientation for a human reader
  research-reports/   one report per source: NN_<name>_<source>.md
  builder-logs/       phase logs, scrutiny passes, decisions, tests
  deliverables/       THE SKILL - clean room, no builder artifacts ever
```

## AGENT.md - the authority file

The single file a fresh session reads to resume. It carries, in order:

1. **What this project is** - the one skill it emits, and why the work is externalised.
2. **Objectives** - what done means, plus explicit out of scope.
3. **Build criteria & principles** - the pass/fail criteria and the standing principles every
   decision obeys.
4. **Process** - the numbered phases, so the next session knows where it is.
5. **Directory map & routing** - the folder tree plus a trigger / read / write table.
6. **Sources** - the corpus with exact URLs and each report's filename.
7. **Resume / status** - the current phase, what is queued, what is blocked, the date.
   **Update this at the end of every session.**

## Routing table (adapt per project)

| Trigger | Read | Write |
| --- | --- | --- |
| Starting / resuming | AGENT.md end block, latest `builder-logs/` entry | AGENT.md resume block |
| Mining a source | the process phase for mining | `research-reports/NN_<name>_<source>.md` |
| Consolidating | all `research-reports/` | `builder-logs/` note + summary report |
| Decision / scrutiny / dead end | prior `builder-logs/` entries | `builder-logs/YYYY-MM-DD_<topic>.md` |
| Building the skill | `builder-logs/` blueprint | **only** files under `deliverables/` |

## Naming

- `-` replaces spaces; `_` separates title sections (`Scene-2_Script_ENGLISH.md`).
- Python file names use underscores (`test_structure.py`), never hyphens, so the module can be
  imported by name.
- Dates are `YYYY-MM-DD`.
- Report files: `NN_<name>_<source>.md`. The source qualifier keeps two sources that share a
  skill name (e.g. two `code-explainer`s) distinct.

## Clean room

Nothing from `research-reports/` or `builder-logs/` is ever copied into `deliverables/`. The
skill is written as original text from the blueprint. The skill directory carries no provenance,
no "(see rule N)", no decision logs.

## Install

Copy the **skill only** (never the project reports) into `~/.hermes/skills/<category>/<skill>/`,
then prove the pair matches:

```bash
diff -rq <project>/deliverables/<skill> ~/.hermes/skills/<category>/<skill>
```

Must be silent. Never delete the previous version; archive it.
