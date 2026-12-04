#!/usr/bin/env python3
"""Structural test for a built skill.

Run it as a script, pointing at the skill directory:
    python3 test_structure.py <skill_dir>
or import it and call run():
    from test_structure import run
    failed = run("<skill_dir>")

Checks: frontmatter fields, a self-contained "Use when" description under 70 chars, the section
names, no em dash, and no builder vocabulary. Exit 0 on all-pass.
"""
import re
import sys
from pathlib import Path

SECTIONS = ["## When to use", "## Files"]
BUILDER_WORDS = ["blueprint", "scrutin", "research-report", "consolidat", "builder log"]


def run(skill_dir):
    """Return [(check_name, ok), ...] for a skill directory. Importable, no side effects."""
    skill_dir = Path(skill_dir)
    skill = (skill_dir / "SKILL.md").read_text()
    fm = skill.split("---")[1] if skill.startswith("---") else ""
    checks = []

    def check(name, ok):
        checks.append((name, ok))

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

    for f in sorted(skill_dir.rglob("*.md")):
        t = f.read_text()
        check(f"no em dash in {f.name}", "\u2014" not in t)
        low = t.lower()
        check(f"no builder vocabulary in {f.name}", not [w for w in BUILDER_WORDS if w in low])

    return checks


def main():
    skill_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("deliverables/<skill>")
    checks = run(skill_dir)
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    failed = [n for n, ok in checks if not ok]
    print(f"\n{'ALL PASS' if not failed else str(len(failed)) + ' FAILED'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
