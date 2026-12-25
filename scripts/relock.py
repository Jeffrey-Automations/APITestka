"""Regenerate the hash-locked requirement files under ``.github/requirements`` with uv.

    python scripts/relock.py                   # re-resolve, keeping every pin that still fits
    python scripts/relock.py -P docutils       # move one package
    python scripts/relock.py --upgrade         # move everything

Dependabot rewrites these files for the platform it runs on, so its pull requests drop the pins that
only another platform or the build backend needs (``pywin32``, ``setuptools``) and fail CI. This script
runs the ``uv pip compile`` command each lock records in its header instead, so the result covers what
the lock covered before. A release younger than ``COOLDOWN_DAYS`` is never picked, the wait Dependabot
applies; ``-P`` for a security fix that cannot wait takes ``--cooldown-days 0``.
"""
from __future__ import annotations

import argparse
import datetime
import os
import re
import shlex
import shutil
import subprocess  # nosec B404 - runs uv with the arguments the lock files record, no shell
import sys
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK_DIRECTORY = ".github/requirements"
WORKFLOW_DIRECTORY = ".github/workflows"
COOLDOWN_DAYS = 7
CUT_OFF_VARIABLE = "UV_EXCLUDE_NEWER"
COMMAND_LINE = re.compile(r"^#\s+(uv pip compile .+)$", re.MULTILINE)
CUT_OFF_OPTION = re.compile(r"(--exclude-newer )\d{4}-\d{2}-\d{2}")


def recorded_command(lock_text: str) -> list[str]:
    """Return the arguments after ``uv`` of the command in a lock file's header."""
    match = COMMAND_LINE.search(lock_text)
    if match is None:
        raise ValueError("the lock file does not record its uv pip compile command")
    return shlex.split(match.group(1))[1:]


def with_cut_off(command: Sequence[str], cut_off: str) -> list[str]:
    """Move the date of ``--exclude-newer`` when the command has one."""
    moved = list(command)
    if "--exclude-newer" in moved:
        moved[moved.index("--exclude-newer") + 1] = cut_off
    return moved


def move_documented_cut_off(root: Path, cut_off: str) -> None:
    """Move the date in the copies of the command that the workflow comments carry."""
    for workflow in sorted((root / WORKFLOW_DIRECTORY).glob("*.yml")):
        text = workflow.read_text(encoding="utf-8")
        moved = CUT_OFF_OPTION.sub(rf"\g<1>{cut_off}", text)
        if moved != text:
            workflow.write_text(moved, encoding="utf-8", newline="\n")


def relock(root: Path, uv: str, cut_off: str, upgrades: Sequence[str]) -> None:
    """Run each lock's own command, with ``upgrades`` (uv's ``--upgrade`` / ``-P`` options) added."""
    environment = {**os.environ, CUT_OFF_VARIABLE: cut_off}
    for lock in sorted((root / LOCK_DIRECTORY).glob("*.txt")):
        command = with_cut_off(recorded_command(lock.read_text(encoding="utf-8")), cut_off)
        print(f"relock {lock.name}")
        # uv leaves the upgrade options out of the header it writes, so the recorded command stays the same.
        subprocess.run([uv, *command, "--quiet", *upgrades], cwd=root, env=environment, check=True)  # nosec B603
    move_documented_cut_off(root, cut_off)


def main(argv: Sequence[str] | None = None) -> int:
    """Parse the command line and regenerate the locks."""
    parser = argparse.ArgumentParser(description="Regenerate the hash-locked requirement files.")
    parser.add_argument("--upgrade", action="store_true", help="move every pin to the newest allowed release")
    parser.add_argument("-P", "--upgrade-package", action="append", default=[], metavar="NAME",
                        help="move only this package; repeatable")
    parser.add_argument("--cooldown-days", type=int, default=COOLDOWN_DAYS,
                        help="ignore releases younger than this many days")
    args = parser.parse_args(argv)
    uv = shutil.which("uv")
    if uv is None:
        print("relock: uv is not installed (pip install uv)", file=sys.stderr)
        return 2
    today = datetime.datetime.now(datetime.timezone.utc).date()
    cut_off = (today - datetime.timedelta(days=args.cooldown_days)).isoformat()
    upgrades = ["--upgrade"] if args.upgrade else [part for name in args.upgrade_package for part in ("-P", name)]
    relock(ROOT, uv, cut_off, upgrades)
    return 0


if __name__ == "__main__":
    sys.exit(main())
