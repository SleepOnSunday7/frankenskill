#!/usr/bin/env python3
"""Deterministic gate for a built skill.

Checks a skill directory with no model in the loop:

  1. frontmatter        SKILL.md exists, has YAML frontmatter, with name + description
  2. description        non-empty, one line
  3. sections          at least one '## ' heading
  4. budget            body under 500 lines and under 3000 words
  5. em-dash           warns on an em dash (U+2014)
  6. provenance        no '(see rule' / 'per rule', and none of LEAK_TOKENS
  7. identity-files    does not instruct a write to SOUL.md / MEMORY.md / AGENTS.md
  8. paths            every references/, scripts/ or templates/ path in SKILL.md exists

Findings are pattern-based and can be false positives (a prohibition that names
an identity file). Triage each. The exit code is non-zero when any hard check
fails. Warnings do not fail the run.

Usage:
    python3 check_skill.py <skill-dir>
Env:
    LEAK_TOKENS   comma-separated strings that must not appear (project names,
                  report filenames). Set it for the skill under test. Default: none.
"""

import os
import re
import sys

BODY_LINE_CAP = 500
BODY_WORD_CAP = 3000
EM_DASH = "\u2014"
IDENTITY = re.compile(
    r"(write|edit|append|overwrite|modify|update|save)\b[^\n]{0,40}?`?(SOUL|MEMORY|AGENTS)\.md"
    r"|>>\s*`?(SOUL|MEMORY|AGENTS)\.md", re.I)
NEGATION = re.compile(r"\b(never|not|no|don't|do not|must not|cannot)\b", re.I)


def parse_frontmatter(text):
    if not text.startswith("---"):
        return None, text
    end = text.find("\n---", 3)
    if end == -1:
        return None, text
    fm = text[3:end]
    body = text[end + 4:]
    fields = {}
    for line in fm.splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            fields[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return fields, body


def main(argv):
    if len(argv) < 2:
        print("usage: check_skill.py <skill-dir>", file=sys.stderr)
        return 1
    skill = argv[1].rstrip("/")
    md = os.path.join(skill, "SKILL.md")
    checks = []  # (name, status, detail); status in PASS/FAIL/WARN

    if not os.path.isfile(md):
        print("FAIL: no SKILL.md in %s" % skill)
        return 1
    text = open(md, encoding="utf-8").read()
    fields, body = parse_frontmatter(text)

    # 1 + 2 frontmatter and description
    if fields is None:
        checks.append(("frontmatter", "FAIL", "no YAML frontmatter"))
    elif not fields.get("name"):
        checks.append(("frontmatter", "FAIL", "missing 'name'"))
    elif not fields.get("description"):
        checks.append(("frontmatter", "FAIL", "missing 'description'"))
    else:
        checks.append(("frontmatter", "PASS", "name=%s" % fields["name"]))
        if "\n" in fields["description"]:
            checks.append(("description", "FAIL", "description is not one line"))
        else:
            n = len(fields["description"])
            note = " (%d chars)" % n
            if n > 250:
                checks.append(("description", "WARN", "over 250 chars" + note))
            else:
                checks.append(("description", "PASS", "one line" + note))

    # 3 sections
    headings = re.findall(r"^##\s+\S", body, re.M)
    if headings:
        checks.append(("sections", "PASS", "%d '## ' headings" % len(headings)))
    else:
        checks.append(("sections", "FAIL", "no '## ' heading"))

    # 4 budget
    lines = body.count("\n") + 1
    words = len(body.split())
    ok = lines <= BODY_LINE_CAP and words <= BODY_WORD_CAP
    checks.append(("budget", "PASS" if ok else "FAIL",
                   "%d lines, %d words (cap %d/%d)" % (lines, words, BODY_LINE_CAP, BODY_WORD_CAP)))

    # 5 em dash
    if EM_DASH in text:
        checks.append(("em-dash", "WARN", "contains U+2014; replace with a colon, comma or parentheses"))
    else:
        checks.append(("em-dash", "PASS", "none"))

    # 6 provenance markers
    leak = os.environ.get("LEAK_TOKENS", "")
    tokens = [t.strip() for t in leak.split(",") if t.strip()]
    hits = [t for t in tokens if t and t in text]
    for marker in ("(see rule", "per rule"):
        if marker in text:
            hits.append(marker)
    if hits:
        checks.append(("provenance", "FAIL", "found: " + ", ".join(hits)))
    else:
        checks.append(("provenance", "PASS", "no provenance markers"))

    # 7 identity-file writes
    bad = []
    for lineno, line in enumerate(text.splitlines(), 1):
        m = IDENTITY.search(line)
        if m and not NEGATION.search(line[:m.start()]):
            bad.append(lineno)
    if bad:
        checks.append(("identity-files", "FAIL", "instructs a write at line(s) %s" % bad))
    else:
        checks.append(("identity-files", "PASS", "no identity-file write"))

    # 8 reference paths exist
    missing = []
    named = re.findall(r"(?<![\w/.~-])((?:references|scripts|templates)/[\w./-]*\w)", text)
    for ref in sorted(set(named)):
        if not os.path.exists(os.path.join(skill, ref)):
            missing.append(ref)
    if missing:
        checks.append(("paths", "FAIL", "missing: " + ", ".join(missing)))
    else:
        checks.append(("paths", "PASS", "all named paths exist"))

    failed = [c for c in checks if c[1] == "FAIL"]
    print("check_skill: %s" % os.path.basename(skill))
    for name, status, detail in checks:
        mark = {"PASS": "pass", "FAIL": "FAIL", "WARN": "warn"}[status]
        print("  %-14s %-4s  %s" % (name, mark, detail))
    print("  RESULT: %s" % ("FAIL (%d)" % len(failed) if failed else "PASS"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
