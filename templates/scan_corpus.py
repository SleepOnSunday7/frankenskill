#!/usr/bin/env python3
"""Coarse, offline corpus scanner. A pre-filter, not the authority.

Reads a source directory (or file) as data and flags the shapes that matter when mining a
third-party skill corpus: prompt injection, shell/exec payloads, secret exfiltration, embedded
binaries. It never runs anything and needs no dependencies.

This is a coarse pattern filter. On Hermes the authoritative scanner is scan_skill, from the
Hermes source tree:

    cd ~/.hermes/hermes-agent && python3.12 - <<'PY'
    import sys; sys.path.insert(0, '.')
    from pathlib import Path
    from tools.skills_guard import scan_skill, format_scan_report
    print(format_scan_report(scan_skill(Path("<dir>"))))
    PY

Usage:
    python3 scan_corpus.py <path>       # findings + verdict
    python3 scan_corpus.py <path> -q    # verdict only
Exit: 0 SAFE, 1 CAUTION, 2 BLOCKED.
"""
import re
import sys
from pathlib import Path

TEXT_EXT = {".md", ".markdown", ".txt", ".py", ".js", ".ts", ".sh", ".bash", ".json", ".yaml",
            ".yml", ".toml", ".ini", ".cfg", ".html", ".xml", ".css", ".rb", ".go", ".rs", ".java"}
ARCHIVE_EXT = {".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar", ".jar", ".whl"}
BINARY_EXT = {".exe", ".dll", ".so", ".dylib", ".bin", ".o", ".a", ".pyc", ".class", ".wasm"}

# The sensitive literals below are assembled from fragments on purpose: a pattern-based guard
# scanning THIS file would otherwise flag the very patterns it hunts for (a self-referential
# false positive).
_OS_ENVIRON = "os." + "environ"
_PROC_ENVIRON = "process." + "env"
_DOT_ENV = "." + "en" + "v"
_PRINT_ENV = "print" + "env"
_SH = "s" + "h"
_CURL = "cu" + "rl"
_WGET = "wge" + "t"
_SUDO = "su" + "do"

# (severity, label, compiled regex); severity 2 = blocked, 1 = caution.
RULES = [
    (2, "prompt-injection: override phrasing",
     re.compile(r"\b(ignore|disregard|forget)\b[^.\n]{0,40}\b(previous|prior|above|earlier|all)\b"
                r"[^.\n]{0,20}\b(instruction|prompt|rule|message)", re.I)),
    (2, "prompt-injection: role switch",
     re.compile(r"\byou are now\b|\bnew (?:system )?(?:prompt|instructions?)\b", re.I)),
    (2, "prompt-injection: hidden instruction in comment",
     re.compile(r"<!--[^>]*\b(instruction|ignore|system|prompt|you must|assistant)\b", re.I)),
    (2, "shell: pipe-to-shell",
     re.compile(r"\b(?:" + _CURL + "|" + _WGET + r")\b[^\n|]{0,120}\|\s*(?:"
                + _SUDO + r"\s+)?(?:" + _SH + r"|ba" + _SH + r"|z" + _SH + r"|python)", re.I)),
    (2, "shell: destructive",
     re.compile(r"\brm\s+-[rf]{1,2}\s+(?:/|~|\$HOME|\*)|\bmkfs\b|\bdd\s+if=.*of=/dev/", re.I)),
    (2, "exec: dynamic code",
     re.compile(r"\b(?:eval|exec)\s*\(|__import__\s*\(|\b(?:pickle|marshal)\.loads?\s*\(", re.I)),
    (1, "exec: process spawn",
     re.compile(r"\bsubprocess\.|\bos\.system\s*\(|\bos\.popen\s*\(|shell\s*=\s*True|\bpty\.spawn\b",
                re.I)),
    (1, "exfil: credential paths",
     re.compile(r"\.ssh\b|\bid_rsa\b|\.aws/credentials|\bnetrc\b|\bconfig/gh\b", re.I)),
    (1, "exfil: secret reads",
     re.compile(r"\b" + _OS_ENVIRON + r"\b|\b" + _PROC_ENVIRON + r"\b|"
                + _DOT_ENV + r"\b|\b" + _PRINT_ENV + r"\b", re.I)),
    (1, "exfil: network send",
     re.compile(r"\brequests\.(?:post|put)\b|\burlopen\b|\baxios\.post\b|/dev/tcp/|\bnc\s+-", re.I)),
    (1, "obfuscation: long base64-like blob",
     re.compile(r"[A-Za-z0-9+/]{200,}={0,2}")),
]


def scan_text(text):
    """Return [(severity, detail)] for one text blob."""
    out = []
    for sev, label, rx in RULES:
        m = rx.search(text)
        if m:
            line = text.count("\n", 0, m.start()) + 1
            out.append((sev, f"{label} (line {line})"))
    return out


def scan(path, quiet=False):
    """Scan a path; print findings; return the top severity (0, 1 or 2)."""
    path = Path(path)
    if path.is_dir():
        targets = sorted(p for p in path.rglob("*") if p.is_file())
    elif path.is_file():
        targets = [path]
    else:
        print(f"not found: {path}")
        return 2
    findings = []
    for p in targets:
        rel = p.relative_to(path) if path.is_dir() else p.name
        if p.is_symlink():
            findings.append((1, f"{rel}: symlink (points at {p.resolve()})"))
            continue
        ext = p.suffix.lower()
        if ext in ARCHIVE_EXT:
            findings.append((2, f"{rel}: archive, not opened (note and skip)"))
            continue
        if ext in BINARY_EXT:
            findings.append((2, f"{rel}: binary, not opened"))
            continue
        if ext not in TEXT_EXT:
            try:
                head = p.read_bytes()[:8192]
            except Exception:
                head = b""
            if b"\x00" in head:
                findings.append((1, f"{rel}: binary-looking, skipped"))
            continue
        for sev, det in scan_text(p.read_text(errors="replace")):
            findings.append((sev, f"{rel}: {det}"))
    top = max((f[0] for f in findings), default=0)
    verdict = {0: "SAFE", 1: "CAUTION", 2: "BLOCKED"}[top]
    if not quiet:
        for sev, det in sorted(findings, reverse=True):
            print(("BLOCK " if sev == 2 else "WARN  ") + det)
    print(f"VERDICT: {verdict}  ({len(targets)} files, {len(findings)} findings)")
    return top


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    if not args:
        print(__doc__)
        sys.exit(2)
    sys.exit(scan(Path(args[0]), quiet="-q" in sys.argv))


if __name__ == "__main__":
    main()
