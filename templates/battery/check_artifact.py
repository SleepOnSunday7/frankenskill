#!/usr/bin/env python3
"""Block 1 of the battery: deterministic validity of a produced skill. No model.

This is the first gate. If it fails, the artifact is malformed and no judge should run.

    python3 check_artifact.py <skill_dir>
or:
    from check_artifact import run
    checks = run("<skill_dir>")

Input:  a skill directory (containing SKILL.md).
Role:   deterministic checks only. No model, no network, no writes to the live skills dir.
Output: [(check_name, ok), ...]; the script exits 0 when everything passes.

Covers validity (frontmatter, referenced paths), cost (length) and leak (project names). Set
LEAK_TOKENS to a comma-separated list to add the project's own name.

The structural checks (frontmatter fields, section names, em dash, builder vocabulary) live in
../test_structure.py and are reused here, not duplicated.
"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import test_structure  # reuse the existing block, do not copy it

REQUIRED_FIELDS = ("name", "description", "version")
REF_PATH = re.compile(r"(?:references|scripts|templates|assets)/[\w.-]+\.[a-z0-9]+")
MAX_SKILL_LINES = 500
# Tokens that must not appear in the artifact (the builder's own names); extend with LEAK_TOKENS.
DEFAULT_LEAK = ("franken-skill", "frankenskill", "skill-frankensteiner")


def _frontmatter(text):
    """Return the frontmatter body between the first two '---' lines, or None if not closed."""
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    return text[3:end] if end != -1 else None


def run(skill_dir):
    """Deterministic artifact checks. Returns [(check_name, ok), ...]. Importable, no side effects."""
    skill_dir = Path(skill_dir)
    checks = []

    def check(name, ok):
        checks.append((name, ok))

    skill_path = skill_dir / "SKILL.md"
    if not skill_path.is_file():
        check("SKILL.md exists", False)
        return checks
    check("SKILL.md exists", True)

    text = skill_path.read_text()
    fm = _frontmatter(text)
    check("frontmatter is a closed --- block", fm is not None)
    fm = fm or ""

    for field in REQUIRED_FIELDS:
        check(f"frontmatter '{field}' present and non-empty",
              bool(re.search(rf"^{field}:\s*\S", fm, re.M)))

    m = re.search(r"^name:\s*(\S+)", fm, re.M)
    check("name is a lowercase slug",
          bool(m and re.fullmatch(r"[a-z0-9][a-z0-9-]*", m.group(1))))
    check("name matches the directory name", bool(m and m.group(1) == skill_dir.name))

    refs = set(REF_PATH.findall(text))
    missing = [r for r in sorted(refs) if not (skill_dir / r).exists()]
    check(f"all {len(refs)} referenced paths exist", not missing)

    lines = text.count("\n") + 1
    check(f"SKILL.md is not bloated ({lines} lines <= {MAX_SKILL_LINES})", lines <= MAX_SKILL_LINES)

    tokens = list(DEFAULT_LEAK) + [t.strip() for t in os.environ.get("LEAK_TOKENS", "").split(",") if t.strip()]
    blob = " ".join(p.read_text() for p in sorted(skill_dir.rglob("*.md"))).lower()
    hits = sorted({t for t in tokens if t.lower() in blob})
    check(f"no leaked project names (found: {', '.join(hits) or 'none'})", not hits)

    checks.extend(test_structure.run(skill_dir))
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
