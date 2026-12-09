#!/usr/bin/env python3
"""leak-scan: find personal data in a directory or in a git repo's whole history.

Two rule sets:
  * generic rules, built in: emails, IP addresses, card/EIN/SSN-shaped numbers,
    phone numbers, home-directory paths, common API-key shapes.
  * your denylist, never shipped: one regex per line (case-insensitive) naming
    the things only you know are private: your name, machines, people, places.

Exit codes:  0 = scanned, no hits.  1 = scanned, hits found.  2 = did NOT run.
"No denylist" is exit 2 unless you pass --generic-only, so a missing list can
never read as a clean result.

  leak-scan.py --denylist ~/private/denylist.txt --git .     # every commit, every ref
  leak-scan.py --denylist ~/private/denylist.txt --path skills/
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

GIT_TIMEOUT = 120

# Values that look sensitive but are safe placeholders.
SAFE_EMAIL_DOMAINS = {"example.com", "example.org", "example.net", "anthropic.com"}
SAFE_IP_NETS = [ipaddress.ip_network(n) for n in (
    "127.0.0.0/8", "0.0.0.0/32", "192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24",
)]
SAFE_HOME = re.compile(r"/(home|Users)/(you|user|username|me|example|runner)\b")

GENERIC = {
    "email": re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+\.)+[A-Za-z]{2,}\b"),
    "ipv4": re.compile(r"(?<![\d.])(\d{1,3}\.){3}\d{1,3}(?![\d.])"),
    "card": re.compile(r"(?<!\d)(\d[ -]?){12,18}\d(?!\d)"),
    "ein": re.compile(r"(?<![\d-])\d{2}-\d{7}(?![\d-])"),
    "ssn": re.compile(r"(?<![\d-])\d{3}-\d{2}-\d{4}(?![\d-])"),
    "phone": re.compile(r"(?<!\d)\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}(?!\d)"),
    "home-path": re.compile(r"/(home|Users)/[A-Za-z0-9._-]+"),
    "api-key": re.compile(r"\b(sk-ant-[A-Za-z0-9_-]{8,}|gh[pousr]_[A-Za-z0-9]{20,}|xox[abpr]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,})"),
}


def luhn_ok(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
        alt = not alt
    return total % 10 == 0


def generic_is_safe(rule: str, text: str) -> bool:
    if rule == "email":
        domain = text.rsplit("@", 1)[1].lower()
        return any(domain == d or domain.endswith("." + d) for d in SAFE_EMAIL_DOMAINS)
    if rule == "ipv4":
        try:
            ip = ipaddress.ip_address(text)
        except ValueError:
            return True  # 999.1.1.1
        return any(ip in n for n in SAFE_IP_NETS)
    if rule == "card":
        digits = re.sub(r"\D", "", text)
        return not (13 <= len(digits) <= 19 and luhn_ok(digits))
    if rule == "phone":
        return bool(re.search(r"555[-. ]01\d\d$", text))
    if rule == "home-path":
        return bool(SAFE_HOME.match(text))
    return False


@dataclass
class Hit:
    rule: str
    where: str
    snippet: str


def mask(text: str) -> str:
    text = text.strip()
    return text[:3] + "*" * max(0, min(len(text) - 3, 12))


class Scanner:
    def __init__(self, deny: list[tuple[str, re.Pattern]], allow: list[re.Pattern]):
        self.deny = deny
        self.allow = allow
        self.hits: list[Hit] = []
        self.units = 0

    def scan_text(self, text: str, where: str) -> None:
        self.units += 1
        for lineno, line in enumerate(text.splitlines(), 1):
            if any(a.search(line) for a in self.allow):
                continue
            loc = f"{where}:{lineno}"
            for rule, rx in GENERIC.items():
                for m in rx.finditer(line):
                    if not generic_is_safe(rule, m.group(0)):
                        self.hits.append(Hit(rule, loc, mask(m.group(0))))
            for label, rx in self.deny:
                for m in rx.finditer(line):
                    self.hits.append(Hit(f"denylist:{label}", loc, mask(m.group(0))))


def load_denylist(path: Path) -> list[tuple[str, re.Pattern]]:
    out = []
    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        try:
            out.append((f"L{n}", re.compile(line, re.IGNORECASE)))
        except re.error as e:
            raise SystemExit(f"leak-scan: NOT RUN: bad regex on denylist line {n}: {e}")
    if not out:
        raise SystemExit("leak-scan: NOT RUN: denylist has no patterns")
    return out


def git(repo: Path, *args: str, input_bytes: bytes | None = None) -> bytes:
    r = subprocess.run(["git", "-C", str(repo), *args], input=input_bytes,
                       capture_output=True, timeout=GIT_TIMEOUT)
    if r.returncode != 0:
        raise SystemExit(f"leak-scan: NOT RUN: git {' '.join(args)} failed: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout


def scan_git(sc: Scanner, repo: Path) -> None:
    # Every object reachable from any ref or reflog entry, so amended or reset
    # commits count too until they are expired and pruned.
    listing = git(repo, "rev-list", "--all", "--reflog", "--objects").decode(errors="replace")
    blob_paths: dict[str, str] = {}
    for line in listing.splitlines():
        sha, _, path = line.partition(" ")
        if path:
            blob_paths.setdefault(sha, path)
            sc.scan_text(path, f"<path {sha[:8]}>")
    if blob_paths:
        req = "".join(f"{s}\n" for s in blob_paths).encode()
        data = git(repo, "cat-file", "--batch", input_bytes=req)
        i = 0
        while i < len(data):
            nl = data.index(b"\n", i)
            sha, kind, size = data[i:nl].decode().split()
            body = data[nl + 1: nl + 1 + int(size)]
            i = nl + 1 + int(size) + 1
            if kind == "blob" and b"\0" not in body[:8000]:
                sc.scan_text(body.decode("utf-8", errors="replace"), f"{blob_paths[sha]}@{sha[:8]}")
    log = git(repo, "log", "--all", "--reflog", "--format=%H%x1f%an <%ae>%x1f%cn <%ce>%x1f%B%x1e")
    for rec in log.decode(errors="replace").split("\x1e"):
        parts = rec.strip("\n").split("\x1f")
        if len(parts) == 4:
            sha, author, committer, body = parts
            sc.scan_text(f"{author}\n{committer}\n{body}", f"<commit {sha[:8]}>")
    refs = git(repo, "for-each-ref", "--format=%(refname)").decode(errors="replace")
    sc.scan_text(refs, "<refs>")


def scan_path(sc: Scanner, root: Path) -> None:
    files = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts)
    for f in files:
        sc.scan_text(str(f.relative_to(root.parent if root.is_file() else root)), f"<path {f}>")
        try:
            raw = f.read_bytes()
        except OSError as e:
            raise SystemExit(f"leak-scan: NOT RUN: cannot read {f}: {e}")
        if b"\0" not in raw[:8000]:
            sc.scan_text(raw.decode("utf-8", errors="replace"), str(f))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--denylist", type=Path, default=os.environ.get("LEAK_DENYLIST"))
    ap.add_argument("--allow", type=Path, help="regexes; a line matching one is skipped")
    ap.add_argument("--generic-only", action="store_true", help="run without a denylist")
    ap.add_argument("--git", type=Path, help="scan this repo's full history")
    ap.add_argument("--path", type=Path, nargs="*", default=[], help="scan these files or folders")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if not a.git and not a.path:
        ap.error("give --git REPO or --path ...")
    if a.denylist:
        if not Path(a.denylist).is_file():
            print(f"leak-scan: NOT RUN: denylist not found: {a.denylist}", file=sys.stderr)
            return 2
        deny = load_denylist(Path(a.denylist))
    elif a.generic_only:
        deny = []
    else:
        print("leak-scan: NOT RUN: no --denylist (or LEAK_DENYLIST). Pass --generic-only to scan without one.", file=sys.stderr)
        return 2
    allow = []
    if a.allow:
        allow = [re.compile(l.strip()) for l in a.allow.read_text().splitlines() if l.strip() and not l.startswith("#")]

    sc = Scanner(deny, allow)
    try:
        if a.git:
            scan_git(sc, a.git)
        for p in a.path:
            if not p.exists():
                print(f"leak-scan: NOT RUN: path not found: {p}", file=sys.stderr)
                return 2
            scan_path(sc, p)
    except subprocess.TimeoutExpired as e:
        print(f"leak-scan: NOT RUN: timed out: {e.cmd}", file=sys.stderr)
        return 2

    if a.json:
        print(json.dumps({"units": sc.units, "denylist_patterns": len(deny),
                          "hits": [h.__dict__ for h in sc.hits]}, indent=1))
    else:
        for h in sc.hits:
            print(f"{h.rule}\t{h.where}\t{h.snippet}")
        mode = f"{len(deny)} denylist patterns" if deny else "generic rules only"
        print(f"leak-scan: scanned {sc.units} units with {mode}; HITS {len(sc.hits)}", file=sys.stderr)
    return 1 if sc.hits else 0


if __name__ == "__main__":
    sys.exit(main())
