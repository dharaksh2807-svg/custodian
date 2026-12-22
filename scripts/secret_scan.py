"""Lightweight secret scanner for tracked and staged repository files."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Google API key", re.compile(r"AIza[0-9A-Za-z\-_]{30,}")),
    ("Groq API key", re.compile(r"gsk_[0-9A-Za-z\-_]{24,}")),
    ("xAI API key", re.compile(r"xai-[0-9A-Za-z\-_]{24,}")),
    ("GitHub token", re.compile(r"gh[pousr]_[0-9A-Za-z]{30,}")),
    ("OpenAI-style key", re.compile(r"sk-[0-9A-Za-z\-_]{24,}")),
    ("Private key block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]

IGNORE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".woff", ".woff2", ".lock"}
IGNORE_FILES = {"scripts/secret_scan.py", "backend/tests/security/test_redaction.py"}


def list_files() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    paths: list[Path] = []
    for line in result.stdout.splitlines():
        rel = line.strip()
        if not rel or rel in IGNORE_FILES:
            continue
        path = ROOT / rel
        if path.is_file() and path.suffix not in IGNORE_EXTENSIONS:
            paths.append(path)
    return paths


def main() -> int:
    findings: list[str] = []
    for path in list_files():
        rel = path.relative_to(ROOT).as_posix()
        if rel == ".env" or (rel.startswith(".env.") and rel != ".env.example"):
            findings.append(f"Forbidden env file tracked/unignored: {rel}")
            continue
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for label, pattern in PATTERNS:
            if pattern.search(content):
                findings.append(f"Potential {label} detected in {rel}")

    if findings:
        for finding in findings:
            print(finding, file=sys.stderr)
        return 1

    print("Secret scan passed: no credentials detected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
