#!/usr/bin/env python3
"""Structural test for a built skill. Copy into a project's tests/ and point SKILL at it.

Checks: frontmatter fields, a self-contained "Use when" description under 70 chars, the section
names, no em dash, and no builder vocabulary. Exit 0 on all-pass.
"""
import re
import sys
from pathlib import Path

# --- point these at the skill ---
SKILL = Path("deliverables/<skill>")
SECTIONS = ["## When to use", "## Files"]
BUILDER_WORDS = ["blueprint", "scrutin", "research-report", "consolidat", "builder log"]

skill = (SKILL / "SKILL.md").read_text()
fm = skill.split("---")[1] if skill.startswith("---") else ""
checks = []


def check(name, ok):
    checks.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name)


for field in ("name:", "description:", "version:"):
    check(f"frontmatter has {field}", field in fm)

desc = re.search(r'description:\s*"?([^"\n]+)', fm)
check("description present", bool(desc))
if desc:
    d = desc.group(1).strip()
    check('description starts with "Use when"', d.startswith("Use when"))
    check("description under 70 chars", len(d) < 70)

for s in SECTIONS:
    check(f"SKILL.md section '{s}'", s in skill)

for f in sorted(SKILL.rglob("*.md")):
    t = f.read_text()
    check(f"no em dash in {f.name}", "\u2014" not in t)
    low = t.lower()
    check(f"no builder vocabulary in {f.name}", not [w for w in BUILDER_WORDS if w in low])

failed = [n for n, ok in checks if not ok]
print(f"\n{'ALL PASS' if not failed else str(len(failed)) + ' FAILED'}")
sys.exit(1 if failed else 0)
