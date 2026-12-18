#!/usr/bin/env python3
"""Set the `modified` frontmatter field on notes edited outside Obsidian.

The Linter plugin updates `modified` when Obsidian saves a note, but edits made
by an agent or a plain text editor never pass through it, so those notes would
be missing from the "今日修改" section of the daily note. Run this after editing
to bring the field back in sync.

Notes without a `modified:` line are skipped, which keeps daily notes and tool
docs untouched.

Usage:
    uv run python .scripts/touch_modified.py 80-archive-档案库/Technique-技术/bevy.md
    uv run python .scripts/touch_modified.py --staged
    uv run python .scripts/touch_modified.py --date 2026-10-28 --staged
"""

from __future__ import annotations

import argparse
import datetime as dt
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MODIFIED_KEY = "modified:"


def staged_paths() -> list[Path]:
    out = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "-z"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [REPO / p for p in out.split("\0") if p.endswith(".md")]


def set_modified(path: Path, date: str) -> str:
    """Rewrite the `modified:` line. Returns updated / same / skipped."""
    if not path.is_file():
        return "skipped"
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return "skipped"
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return "skipped"

    new_line = f"{MODIFIED_KEY} {date}\n"
    for idx in range(1, end):
        if lines[idx].startswith(MODIFIED_KEY):
            if lines[idx] == new_line:
                return "same"
            lines[idx] = new_line
            path.write_text("".join(lines), encoding="utf-8")
            return "updated"
    return "skipped"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", help="note paths, relative to the vault root")
    parser.add_argument("--staged", action="store_true", help="all staged markdown files")
    parser.add_argument("--date", default=dt.date.today().isoformat(), help="YYYY-MM-DD")
    args = parser.parse_args()

    targets = [Path(p) if Path(p).is_absolute() else REPO / p for p in args.paths]
    if args.staged:
        targets += staged_paths()
    if not targets:
        parser.error("no paths given (pass paths or --staged)")

    counts = {"updated": 0, "same": 0, "skipped": 0}
    for path in dict.fromkeys(targets):
        status = set_modified(path, args.date)
        counts[status] += 1
        if status == "updated":
            print(f"{args.date}  {path.relative_to(REPO) if path.is_relative_to(REPO) else path}")

    print(
        f"\nupdated: {counts['updated']}  |  already current: {counts['same']}"
        f"  |  no modified field: {counts['skipped']}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
