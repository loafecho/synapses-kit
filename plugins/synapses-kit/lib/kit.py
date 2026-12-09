#!/usr/bin/env python3
"""kit: read this vault's synapses-kit settings.

  kit context <skill>   everything a skill needs: vault root, settings, layout, and
                        the vault's addendum for that skill (or "addendum: none")
  kit get <key>         one setting, e.g. kit get push.command
  kit path <key>        absolute path of a layout location, e.g. kit path inbox
  kit ident             the name and email git would put on a commit here, and whether
                        it looks like a placeholder (exit 0 real, 1 placeholder or none)

Values come from, highest first: the vault's vault-settings.yaml (settings) or
vault-layout.yaml (folders), then the kit's defaults.yaml. A key the kit does not
know is an error (exit 2), so a typo never reads as "unset".

The vault is VAULT_ROOT if set, else the nearest folder at or above the current
one that holds a settings file, else the git repository the current folder is
in, else the current folder. Both settings files are optional. Run from the
home folder or the top of the disk with none of those, it is exit 3.
"""
from __future__ import annotations

import os
import re
import subprocess
from datetime import date
import sys
from pathlib import Path

LIB = Path(__file__).resolve().parent
SETTINGS_FILE = "vault-settings.yaml"
LAYOUT_FILE = "vault-layout.yaml"
SCHEMA = 1
NO_SETTINGS = "no vault-settings.yaml or vault-layout.yaml found, so every value below is a kit default (/synapses-kit:setup creates them); "
# Skills that create notes get the frontmatter block, so every one of them writes the same keys.
WRITES_NOTES = ("new-note", "ingest", "document", "process-inbox", "close-project")
# The status a new note starts with, by kind. Every kind not listed starts at notes.default_status.
STATUS_BY_KIND = {"person": "evergreen", "task": "open"}
# How every skill talks to the user. One rule here, not a copy in each skill.
PLAIN_WORDS = ("replies to the user: plain words. Don't use git or note-format terms (git mv, mv, commit, committed, staged, "
               "untracked, commit hashes, wikilink, frontmatter, YAML) unless the user used them first or this skill's report "
               "format spells them out. Not \"moved with mv because git mv failed\" or \"saved but not committed\": "
               "say \"moved\", \"link\", \"the note's header\", \"saved here, not backed up until you run /push\".")


def parse_flat(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.split("#", 1)[0].rstrip() if not raw.lstrip().startswith("#") else ""
        if not line.strip():
            continue
        key, sep, val = line.partition(":")
        if not sep:
            raise SystemExit(f"kit: {path}:{n}: expected 'key: value'")
        out[key.strip()] = val.strip()
    return out


def find_vault() -> tuple[Path, str]:
    if os.environ.get("VAULT_ROOT"):
        return Path(os.environ["VAULT_ROOT"]), "VAULT_ROOT"
    here = Path.cwd().resolve()
    for d in (here, *here.parents):
        if (d / SETTINGS_FILE).is_file() or (d / LAYOUT_FILE).is_file():
            return d, "found from the current folder"
    if os.environ.get("CLAUDE_PROJECT_DIR"):
        return Path(os.environ["CLAUDE_PROJECT_DIR"]), "CLAUDE_PROJECT_DIR (no settings files found)"
    # A vault that has never been set up: use the git repository the user is in, else the folder itself.
    for d in (here, *here.parents):
        if (d / ".git").exists():
            return d, NO_SETTINGS + "using the git repository you are in"
    if here in (Path(here.anchor), Path.home().resolve()):
        raise SystemExit(3)  # never treat the whole disk or the home folder as a vault
    return here, NO_SETTINGS + "using the current folder"


def load() -> tuple[Path, str, dict[str, tuple[str, str]]]:
    vault, how = find_vault()
    defaults = parse_flat(LIB / "defaults.yaml")
    resolved = {k: (v, "default") for k, v in defaults.items()}
    sf, lf = vault / SETTINGS_FILE, vault / LAYOUT_FILE
    if sf.is_file():
        for k, v in parse_flat(sf).items():
            resolved[k] = (v, SETTINGS_FILE)
    if lf.is_file():
        for k, v in parse_flat(lf).items():
            resolved["layout." + k] = (v, LAYOUT_FILE)  # the vault may add its own locations
    schema = resolved["schema"][0]
    if not schema.isdigit() or int(schema) > SCHEMA:
        raise SystemExit(f"kit: {sf} has schema {schema}; this kit reads schema {SCHEMA}. Update the plugin.")
    for k, (v, src) in resolved.items():
        if (k.startswith("layout.") or k == "addenda.dir") and not inside(vault, v):
            name = k[7:] if k.startswith("layout.") else k
            raise SystemExit(f"kit: {src} sets '{name}' to '{v}', which is outside the vault. "
                             "Every folder must be a path inside the vault folder. Fix that line and run again.")
    return vault, how, resolved


def inside(vault: Path, value: str) -> bool:
    """True when a settings path stays in the vault: relative, no home shorthand, and no '..' or symlink out."""
    if not value or value.startswith("~") or Path(value).is_absolute():
        return False
    root = vault.resolve()
    target = (root / value).resolve()
    return target == root or root in target.parents


def need(resolved: dict, key: str) -> str:
    if key not in resolved:
        print(f"kit: unknown key '{key}'. Known keys: kit context <skill> lists them.", file=sys.stderr)
        raise SystemExit(2)
    return resolved[key][0]


PLACEHOLDER_NAMES = {"me", "user", "root", "your name", "name", "admin", "test", "unknown"}
PLACEHOLDER_DOMAIN = re.compile(r"(^|\.)(example\.(com|org|net)|localhost|localdomain|invalid|local)$", re.I)


def placeholder(name: str, email: str) -> str:
    """Why this name and email look like a stand-in, or '' when they look real. Only these patterns count."""
    if not name.strip() or not email.strip():
        return "no name or email set"
    if name.strip().lower() in PLACEHOLDER_NAMES:
        return f"the name '{name.strip()}' is a stand-in"
    if "@" not in email:
        return "the email has no @"
    if PLACEHOLDER_DOMAIN.search(email.rsplit("@", 1)[1].strip()):
        return f"the email domain '{email.rsplit('@', 1)[1].strip()}' is a placeholder"
    return ""


def ident(vault: Path) -> tuple[int, str]:
    """(0, line) for a real-looking identity, (1, line) for a placeholder or none. Never raises."""
    try:
        r = subprocess.run(["git", "-C", str(vault), "var", "GIT_AUTHOR_IDENT"],
                           capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, f"commit name: could not check ({e}); ask the user before committing"
    m = re.match(r"^(.*?) <(.*)> \d+ [+-]\d{4}$", r.stdout.strip())
    if r.returncode or not m:
        return 1, "commit name: NONE (git has no name and email here); ask the user before committing"
    name, email = m.group(1), m.group(2)
    why = placeholder(name, email)
    if why:
        return 1, f"commit name: PLACEHOLDER {name} <{email}> ({why}); ask the user before committing"
    return 0, f"commit name: OK {name} <{email}>"


def context(skill: str) -> None:
    vault, how, resolved = load()
    print(f"synapses-kit context for /{skill}")
    print(f"vault: {vault}  ({how})")
    print("settings:")
    for k, (v, src) in resolved.items():
        if not k.startswith("layout."):
            print(f"  {k} = {v or '(empty)'}  [{src}]")
    print("folders:")
    for k, (v, src) in resolved.items():
        if k.startswith("layout."):
            print(f"  {k[7:]} = {v}  [{src}]")
    if skill in WRITES_NOTES:
        req = [k.strip() for k in need(resolved, "notes.required_fields").split(",") if k.strip()]
        kinds = "".join(f"{s} for a {k} note, " for k, s in STATUS_BY_KIND.items())
        print("frontmatter for a new note (copy it, then fill each <...>; this status wins over a template's):")
        print("  ---")
        print(f"  created: {date.today().isoformat()}")
        print("  tags: [<3-5 existing tags>]")
        print(f"  status: <one word: {kinds}{need(resolved, 'notes.default_status')} for any other note>")
        for k in req:
            print(f"  {k}: <required by this vault>")
        print("  ---")
    if skill == "push" and (vault / ".git").exists():
        print(ident(vault)[1])
    print(PLAIN_WORDS)
    add = vault / need(resolved, "addenda.dir") / f"{skill}.md"
    if add.is_file():
        print(f"addendum: {add.relative_to(vault)}  (the vault owner's rules for this skill; follow them, they win over the skill where they conflict)")
        print("--- begin addendum ---")
        print(add.read_text(encoding="utf-8").rstrip())
        print("--- end addendum ---")
    else:
        print(f"addendum: none  (no {add.relative_to(vault)})")


def main(argv: list[str]) -> int:
    if argv == ["ident"]:
        try:
            vault, _ = find_vault()
        except SystemExit as e:
            if e.code == 3:
                print("kit: no vault found: run this from inside the vault folder, or set VAULT_ROOT to it", file=sys.stderr)
            raise
        code, line = ident(vault)
        print(line)
        return code
    if len(argv) != 2 or argv[0] not in ("context", "get", "path"):
        print(__doc__, file=sys.stderr)
        return 2
    cmd, arg = argv
    try:
        if cmd == "context":
            context(arg)
            return 0
        vault, _, resolved = load()
    except SystemExit as e:
        if e.code == 3:
            print("kit: no vault found: run this from inside the vault folder, or set VAULT_ROOT to it", file=sys.stderr)
        raise
    if cmd == "get":
        print(need(resolved, arg))
    else:
        print(vault / need(resolved, "layout." + arg))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
