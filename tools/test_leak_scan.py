"""Tests for leak-scan. Run: python3 -m unittest tools/test_leak_scan.py

Planted values are assembled at runtime so this file never trips the scan
of the repo it lives in.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCAN = Path(__file__).with_name("leak-scan.py")
AT = "@"
PLANTED_EMAIL = "jane.roe" + AT + "corp-private.test"
PLANTED_NAME = "Zeb" + "ulon Quark"


def run(*args, cwd=None):
    env = {k: v for k, v in os.environ.items() if k != "LEAK_DENYLIST"}
    return subprocess.run([sys.executable, str(SCAN), *args], capture_output=True, text=True, cwd=cwd, env=env, timeout=60)


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, timeout=30,
                   env={**os.environ, "GIT_AUTHOR_NAME": "Kit Test", "GIT_AUTHOR_EMAIL": "kit" + AT + "example.com",
                        "GIT_COMMITTER_NAME": "Kit Test", "GIT_COMMITTER_EMAIL": "kit" + AT + "example.com"})


class LeakScanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="leakscan-"))
        self.deny = self.tmp / "deny.txt"
        self.deny.write_text("# private\nzeb" + "ulon\\s+quark\n")

    def repo(self):
        r = self.tmp / "repo"
        r.mkdir()
        git(r, "init", "-q", "-b", "main")
        return r

    def test_no_denylist_does_not_run(self):
        p = self.tmp / "a.md"
        p.write_text("hello\n")
        res = run("--path", str(p))
        self.assertEqual(res.returncode, 2)
        self.assertIn("NOT RUN", res.stderr)

    def test_missing_denylist_file_does_not_run(self):
        res = run("--denylist", str(self.tmp / "nope.txt"), "--path", str(self.tmp))
        self.assertEqual(res.returncode, 2)

    def test_clean_placeholders_pass(self):
        p = self.tmp / "ok.md"
        p.write_text("mail you" + AT + "example.com from 192.0.2.10, call 555-555-0123, see /home/you/vault\n")
        res = run("--denylist", str(self.deny), "--path", str(p))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_deleted_file_in_old_commit_is_found(self):
        r = self.repo()
        (r / "note.md").write_text(f"ping {PLANTED_EMAIL} and {PLANTED_NAME}\n")
        git(r, "add", ".")
        git(r, "commit", "-qm", "add")
        (r / "note.md").unlink()
        git(r, "commit", "-qam", "remove")
        res = run("--denylist", str(self.deny), "--git", str(r))
        self.assertEqual(res.returncode, 1, res.stderr)
        self.assertIn("email\tnote.md@", res.stdout)
        self.assertIn("denylist:", res.stdout)
        self.assertNotIn(PLANTED_EMAIL, res.stdout)  # values are masked

    def test_commit_message_and_identity_are_scanned(self):
        r = self.repo()
        (r / "x.md").write_text("fine\n")
        git(r, "add", ".")
        git(r, "commit", "-qm", f"thanks {PLANTED_NAME}")
        res = run("--denylist", str(self.deny), "--git", str(r))
        self.assertEqual(res.returncode, 1)
        self.assertIn("<commit", res.stdout)

    def test_generic_shapes(self):
        p = self.tmp / "bad.md"
        card = "4111 1111 " + "1111 1111"
        p.write_text(f"ein 12-34{'56789'}\nip 10.0.{'4.2'}\ncard {card}\n/home/{'realuser'}/x\n")
        res = run("--generic-only", "--path", str(p))
        self.assertEqual(res.returncode, 1)
        for rule in ("ein", "ipv4", "card", "home-path"):
            self.assertIn(rule + "\t", res.stdout)


if __name__ == "__main__":
    unittest.main()
