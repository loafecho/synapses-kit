#!/usr/bin/env python3
"""setup: put the starter vault's files into this vault, adding only what is missing.

  setup.py plan  [--vault DIR]   list what would be added; writes nothing
  setup.py apply [--vault DIR]   add the missing files

It never overwrites, renames or deletes a file. Running it again is safe and is
also the check: it lists starter files you have changed (kept as yours), files
the starter gained since you set up, and settings keys the kit added or does not
know.

Lines it prints, one per file:
  ADD      missing here; `apply` creates it
  ADDED    created by this run
  SAME     already here and identical to the starter
  KEEP     already here and different: yours, left alone
  BLOCKED  something is in the way (a folder where a file goes, a link out of the vault)

Exit codes: 0 = ran, nothing blocked. 1 = ran, at least one file was blocked or
failed. 2 = bad usage or an unreadable settings file. 3 = no vault to set up
(run it inside the vault folder, or pass --vault).

The vault is --vault, else VAULT_ROOT, else the nearest folder at or above the
current one that holds a settings file, else the current folder.
"""
from __future__ import annotations

import os
import re
import sys
import tempfile
from datetime import date
from pathlib import Path

LIB = Path(__file__).resolve().parent
sys.path.insert(0, str(LIB))
import kit  # noqa: E402  (same folder; one place decides where the vault is)

STARTER = LIB.parent / "starter"
DATE_TOKEN = "{{setup_date}}"  # stamped with today's date on copy
RENAME = {"gitignore": ".gitignore"}  # a real .gitignore in the starter would hide files from the kit's own repo


def starter_files() -> list[Path]:
    if not STARTER.is_dir():
        print(f"setup: starter folder not found at {STARTER}", file=sys.stderr)
        raise SystemExit(2)
    files = sorted(p for p in STARTER.rglob("*") if p.is_file())
    if not files:
        print(f"setup: starter folder {STARTER} is empty", file=sys.stderr)
        raise SystemExit(2)
    return files


def folder_map(vault: Path) -> list[tuple[str, str]]:
    """Each starter folder and where this vault keeps it, per its own layout file; longest first.
    A vault set up with `people: Team` gets the starter's People/ files in Team/, not a second folder.
    A renamed folder that points outside the vault is ignored here; kit.py refuses it when a skill runs."""
    lf = vault / kit.LAYOUT_FILE
    if not lf.is_file():
        return []
    try:
        theirs = kit.parse_flat(lf)
    except SystemExit as e:
        print(f"setup: cannot read {kit.LAYOUT_FILE}: {e}", file=sys.stderr)
        raise SystemExit(2)
    ours = kit.parse_flat(STARTER / kit.LAYOUT_FILE)
    # Every starter folder is listed, renamed or not, so the most specific one decides:
    # a vault that renames Projects but keeps `seeds: Projects/Seeds` keeps its seeds there.
    pairs = []
    for k, v in ours.items():
        new = theirs.get(k, "").strip("/")
        pairs.append((v.strip("/"), new if new and kit.inside(vault, new) else v.strip("/")))
    return sorted(pairs, key=lambda p: -len(p[0]))


def dest_for(vault: Path, src: Path, renamed: list[tuple[str, str]] = ()) -> Path:
    rel = src.relative_to(STARTER)
    rel = rel.with_name(RENAME.get(rel.name, rel.name))
    posix = rel.as_posix()
    for old, new in renamed:
        if posix == old or posix.startswith(old + "/"):
            return vault / (new + posix[len(old):])
    return vault / rel


def same(starter_text: str, theirs: str) -> bool:
    """Identical, allowing any date where the starter has its date token."""
    pattern = re.escape(starter_text).replace(re.escape(DATE_TOKEN), r"\d{4}-\d{2}-\d{2}")
    return re.fullmatch(pattern, theirs) is not None


def inside(vault: Path, dest: Path) -> bool:
    """True when dest's nearest existing parent really is inside the vault (no link leading out)."""
    p = dest.parent
    while not p.exists():
        p = p.parent
    try:
        p.resolve().relative_to(vault.resolve())
    except ValueError:
        return False
    return True


def write_new(dest: Path, text: str) -> bool:
    """Create dest with text. Never replaces: returns False if dest appeared meanwhile.
    A crash leaves either no file or the whole file, never half of one."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=dest.parent, prefix=".setup-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(tmp, dest)  # fails if dest exists, so nothing is ever overwritten
        except FileExistsError:
            return False
        except OSError:  # a filesystem without hard links
            try:
                with open(dest, "x", encoding="utf-8") as f:
                    f.write(text)
            except FileExistsError:
                return False
        return True
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def settings_report(vault: Path) -> list[str]:
    """Keys the kit knows that the vault's files do not set, and keys it does not know."""
    out: list[str] = []
    defaults = kit.parse_flat(LIB / "defaults.yaml")
    for fname, prefix in ((kit.SETTINGS_FILE, ""), (kit.LAYOUT_FILE, "layout.")):
        f = vault / fname
        if not f.is_file():
            continue
        try:
            theirs = {prefix + k: v for k, v in kit.parse_flat(f).items()}
        except SystemExit as e:
            print(f"setup: cannot read {fname}: {e}", file=sys.stderr)
            raise SystemExit(2)
        known = {k for k in defaults if k.startswith("layout.") == bool(prefix)}
        for k in sorted(known - set(theirs)):
            out.append(f"NEW KEY  {fname}: {k[len(prefix):]} is not set here; the kit uses its default ({defaults[k] or 'empty'})")
        if not prefix:  # a layout file may name its own locations; a settings file may not
            for k in sorted(set(theirs) - known):
                out.append(f"UNKNOWN  {fname}: {k} is not a key this kit reads (a typo, or a newer kit wrote it)")
    return out


def run(mode: str, vault: Path) -> int:
    if not vault.is_dir():
        print(f"setup: {vault} is not a folder", file=sys.stderr)
        return 3
    today = date.today().isoformat()
    counts = {"ADD": 0, "ADDED": 0, "SAME": 0, "KEEP": 0, "BLOCKED": 0}
    renamed = folder_map(vault)
    for src in starter_files():
        dest = dest_for(vault, src, renamed)
        rel = dest.relative_to(vault)
        text = src.read_text(encoding="utf-8")
        if dest.is_symlink() or not inside(vault, dest):
            state = "BLOCKED"
            why = "  (a link here leads out of the vault)"
        elif dest.is_file():
            try:
                state = "SAME" if same(text, dest.read_text(encoding="utf-8")) else "KEEP"
            except (OSError, UnicodeDecodeError):
                state = "KEEP"
            why = "  (yours differs from the starter; left alone)" if state == "KEEP" else ""
        elif dest.exists() or any(p.is_file() for p in dest.parents if p != vault and vault in p.parents):
            state, why = "BLOCKED", "  (something else is in the way at this path)"
        elif mode == "plan":
            state, why = "ADD", ""
        else:
            try:
                created = write_new(dest, text.replace(DATE_TOKEN, today))
                state, why = ("ADDED", "") if created else ("KEEP", "  (appeared while setup ran; left alone)")
            except OSError as e:
                state, why = "BLOCKED", f"  ({e.strerror or e})"
        counts[state] += 1
        print(f"{state:<8} {rel}{why}")
    notes = settings_report(vault)
    for line in notes:
        print(line)
    print(
        f"setup {mode}: vault {vault}: "
        + ", ".join(f"{n} {k.lower()}" for k, n in counts.items() if n)
        + (f", {len(notes)} settings notes" if notes else "")
    )
    if mode == "plan" and counts["ADD"]:
        print("nothing was written. Run `apply` to add the files marked ADD.")
    if not (vault / ".git").exists():
        print("note: this folder is not a git repository yet. The kit's push skill needs one (`git init -b main`).")
    return 1 if counts["BLOCKED"] else 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("plan", "apply"):
        print(__doc__, file=sys.stderr)
        return 2
    mode, rest = argv[0], argv[1:]
    if rest and (len(rest) != 2 or rest[0] != "--vault"):
        print(__doc__, file=sys.stderr)
        return 2
    if rest:
        vault = Path(rest[1]).expanduser().resolve()
        if vault in (Path(vault.anchor), Path.home().resolve()):
            print("setup: refusing to set up the home folder or the top of the disk as a vault", file=sys.stderr)
            return 3
    else:
        # The vault that holds the current folder if there is one, else the current folder itself.
        # Not the enclosing git repository: a notes folder inside a code repo must not set up the repo.
        here = Path.cwd().resolve()
        if os.environ.get("VAULT_ROOT"):
            vault = Path(os.environ["VAULT_ROOT"]).expanduser().resolve()
        else:
            vault = next((d for d in (here, *here.parents)
                          if (d / kit.SETTINGS_FILE).is_file() or (d / kit.LAYOUT_FILE).is_file()), here)
        if vault in (Path(vault.anchor), Path.home().resolve()):
            print("setup: no vault found: run this from inside the vault folder, or pass --vault DIR", file=sys.stderr)
            return 3
    return run(mode, Path(vault))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
