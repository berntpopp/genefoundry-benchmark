"""The public tree holds no credential files, held-out items, logs or private paths."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_FILES = re.compile(
    r"(^|/)\.env$|\.(eval|pem|key|p12|seed|sqlite|db)$|^logs/|(^|/)sealed/"
    r"|^data/.*(heldout|/all\.jsonl$)|owner_review|(^|/)LOGBOOK\.md$"
)
FORBIDDEN_TEXT = re.compile(
    r"/home/[a-z][\w.-]*/|-home-[a-z]|/tmp/claude|/Users/\w+/|/sc-(projects|scratch)/|/data/cephfs"
    r"|hpc-[a-z]+-\d+|sk-(or|ant|proj)-[\w-]{16,}|gh[pousr]_\w{30,}|AKIA[0-9A-Z]{16}"
    r"|BEGIN [A-Z ]*PRIVATE KEY|eyJ[\w-]{15,}\.eyJ|://[^/\s:@]+:[^/\s@${<]{6,}@"
)


def _tracked() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True
    )
    return [f for f in out.stdout.split("\0") if f]


def test_no_private_file_is_tracked() -> None:
    assert [f for f in _tracked() if FORBIDDEN_FILES.search(f)] == []


def test_no_private_text_is_tracked() -> None:
    hits = [
        f"{name}:{number}"  # file and line only: never print the match
        for name in _tracked()
        if name != "tests/test_public_tree.py"
        for number, line in enumerate(
            (ROOT / name).read_text(errors="replace").splitlines(), 1
        )
        if FORBIDDEN_TEXT.search(line)
    ]
    assert hits == []
