#!/usr/bin/env python3
"""check-release: two rules that keep installed copies of the kit honest.

  1. Version bump. If anything under plugins/synapses-kit/ differs from --base,
     the version in plugin.json must be higher than it was at --base. People who
     installed the kit only get a change when the version moves.
  2. Frozen skill names. Every name in tools/skill-names.txt must still be a
     skill, with the same `name:` in its SKILL.md. People type these names; a
     rename breaks them. A new skill must be added to the list in the same change.

  check-release.py --base origin/main      compare against a git ref
  check-release.py --names-only            rule 2 only (no git needed)

Exit codes: 0 = both rules hold. 1 = a rule is broken. 2 = the check did not run.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = "plugins/synapses-kit"
MANIFEST = f"{PLUGIN}/.claude-plugin/plugin.json"


def did_not_run(msg: str):
    print(f"check-release: DID NOT RUN: {msg}", file=sys.stderr)
    raise SystemExit(2)


def git(root: Path, *args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        did_not_run(f"git {' '.join(args)}: {e}")


def version(text: str, where: str) -> tuple[int, ...]:
    try:
        v = json.loads(text)["version"]
        if not re.fullmatch(r"\d+\.\d+\.\d+", v):
            raise ValueError(v)
    except (ValueError, KeyError, TypeError) as e:
        did_not_run(f"no usable x.y.z version in {where}: {e}")
    return tuple(int(p) for p in v.split("."))


def check_names(root: Path) -> list[str]:
    listed_file = root / "tools" / "skill-names.txt"
    if not listed_file.is_file():
        did_not_run(f"{listed_file} is missing")
    listed = [n.strip() for n in listed_file.read_text().splitlines() if n.strip() and not n.startswith("#")]
    if not listed:
        did_not_run(f"{listed_file} lists no names")
    skills = root / PLUGIN / "skills"
    if not skills.is_dir():
        did_not_run(f"{skills} is missing")
    problems = []
    for name in listed:
        f = skills / name / "SKILL.md"
        if not f.is_file():
            problems.append(f"frozen skill '{name}' is gone (renamed or removed)")
            continue
        m = re.search(r"(?m)^name:\s*(\S+)\s*$", f.read_text(encoding="utf-8").split("---")[1] if f.read_text(encoding="utf-8").startswith("---") else "")
        if not m or m.group(1) != name:
            problems.append(f"skill folder '{name}' says name: {m.group(1) if m else '(none)'}")
    for d in sorted(p.name for p in skills.iterdir() if p.is_dir()):
        if d not in listed:
            problems.append(f"skill '{d}' is not in tools/skill-names.txt; add it in the same change")
    return problems


def check_version(root: Path, base: str) -> list[str]:
    if git(root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode != 0:
        did_not_run(f"base ref '{base}' not found (a shallow clone? fetch it first)")
    diff = git(root, "diff", "--quiet", base, "--", PLUGIN)
    untracked = git(root, "ls-files", "--others", "--exclude-standard", "--", PLUGIN).stdout.strip()
    if diff.returncode not in (0, 1):
        did_not_run(f"git diff failed: {diff.stderr.strip()}")
    if diff.returncode == 0 and not untracked:
        return []
    now_file = root / MANIFEST
    if not now_file.is_file():
        did_not_run(f"{MANIFEST} is missing")
    now = version(now_file.read_text(encoding="utf-8"), MANIFEST)
    old = git(root, "show", f"{base}:{MANIFEST}")
    if old.returncode != 0:
        return []  # the plugin did not exist at base: any version is a first version
    was = version(old.stdout, f"{base}:{MANIFEST}")
    if now > was:
        return []
    dots = lambda v: ".".join(map(str, v))  # noqa: E731
    return [f"the plugin changed since {base} but its version is still {dots(now)} (was {dots(was)}): raise it in {MANIFEST}"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base")
    ap.add_argument("--names-only", action="store_true")
    ap.add_argument("--root", default=str(ROOT))
    a = ap.parse_args()
    if not a.base and not a.names_only:
        did_not_run("pass --base REF or --names-only")
    root = Path(a.root)
    problems = check_names(root)
    if a.base:
        problems += check_version(root, a.base)
    for p in problems:
        print(f"check-release: FAIL: {p}")
    if not problems:
        print("check-release: OK" + (f" against {a.base}" if a.base else " (names only)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
