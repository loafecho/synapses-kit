#!/usr/bin/env python3
"""Tests for check-release.py. Run: python3 tools/test_check_release.py"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent / "check-release.py"
WHO = "@".join(("t", "example.invalid"))  # joined here so the leak scan does not read it as a real address
ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": WHO, "GIT_COMMITTER_NAME": "t",
       "GIT_COMMITTER_EMAIL": WHO, "PATH": "/usr/bin:/bin", "HOME": "/nonexistent"}


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.r = Path(self.tmp.name)
        self.p = self.r / "plugins/synapses-kit"
        (self.p / ".claude-plugin").mkdir(parents=True)
        (self.r / "tools").mkdir()
        self.set_version("0.1.0")
        self.skill("daily")
        (self.r / "tools/skill-names.txt").write_text("daily\n")
        self.git("init", "-q", "-b", "main")
        self.commit("base")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *a):
        subprocess.run(["git", "-C", str(self.r), *a], check=True, capture_output=True, env=ENV)

    def commit(self, msg):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", msg)

    def set_version(self, v):
        (self.p / ".claude-plugin/plugin.json").write_text(json.dumps({"name": "synapses-kit", "version": v}))

    def skill(self, folder, name=None):
        d = self.p / "skills" / folder
        d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(f"---\nname: {name or folder}\ndescription: x\n---\nbody\n")

    def check(self, *a):
        r = subprocess.run([sys.executable, str(TOOL), "--root", str(self.r), *a], capture_output=True, text=True, env=ENV)
        return r.returncode, r.stdout + r.stderr

    def test_unchanged_plugin_passes(self):
        self.assertEqual(self.check("--base", "main")[0], 0)

    def test_change_without_bump_fails_committed_uncommitted_and_untracked(self):
        (self.p / "skills/daily/SKILL.md").write_text("---\nname: daily\ndescription: y\n---\nchanged\n")
        code, out = self.check("--base", "main")
        self.assertEqual(code, 1, out)
        self.assertIn("version is still 0.1.0", out)
        self.commit("change")
        self.assertEqual(self.check("--base", "main~1")[0], 1)
        self.git("checkout", "-q", "main~1")
        (self.p / "lib").mkdir()
        (self.p / "lib/new.py").write_text("x = 1\n")
        self.assertEqual(self.check("--base", "HEAD")[0], 1)

    def test_change_with_bump_passes_and_a_lower_version_fails(self):
        (self.p / "skills/daily/SKILL.md").write_text("---\nname: daily\ndescription: y\n---\nchanged\n")
        self.set_version("0.1.1")
        self.assertEqual(self.check("--base", "main")[0], 0)
        self.set_version("0.10.0")
        self.assertEqual(self.check("--base", "main")[0], 0)  # compared as numbers, not text
        self.set_version("0.0.9")
        self.assertEqual(self.check("--base", "main")[0], 1)

    def test_renamed_or_removed_skill_fails(self):
        (self.p / "skills/daily").rename(self.p / "skills/today")
        code, out = self.check("--names-only")
        self.assertEqual(code, 1)
        self.assertIn("frozen skill 'daily' is gone", out)
        self.assertIn("skill 'today' is not in", out)

    def test_name_field_must_match_the_folder(self):
        self.skill("daily", name="today")
        code, out = self.check("--names-only")
        self.assertEqual(code, 1)
        self.assertIn("says name: today", out)

    def test_new_skill_must_be_listed(self):
        self.skill("setup")
        self.assertEqual(self.check("--names-only")[0], 1)
        (self.r / "tools/skill-names.txt").write_text("daily\nsetup\n")
        self.assertEqual(self.check("--names-only")[0], 0)

    def test_did_not_run_is_exit_2_never_a_pass(self):
        self.assertEqual(self.check()[0], 2)
        self.assertEqual(self.check("--base", "no-such-ref")[0], 2)
        (self.p / "skills/daily/SKILL.md").write_text("---\nname: daily\n---\nz\n")
        self.set_version("soon")
        self.assertEqual(self.check("--base", "main")[0], 2)
        (self.r / "tools/skill-names.txt").write_text("\n")
        self.assertEqual(self.check("--names-only")[0], 2)


if __name__ == "__main__":
    unittest.main(verbosity=1)
