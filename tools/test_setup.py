#!/usr/bin/env python3
"""Tests for the setup tool and the starter vault. Run: python3 tools/test_setup.py"""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "synapses-kit"
SETUP = PLUGIN / "lib" / "setup.py"
KIT = PLUGIN / "lib" / "kit.py"
STARTER = PLUGIN / "starter"
sys.path.insert(0, str(PLUGIN / "lib"))
import setup as setup_mod  # noqa: E402


def run(tool, *args, cwd, env=None):
    e = {k: v for k, v in os.environ.items() if k not in ("VAULT_ROOT", "CLAUDE_PROJECT_DIR")}
    e.update(env or {})
    return subprocess.run([sys.executable, str(tool), *args], cwd=cwd, env=e, capture_output=True, text=True, timeout=60)


def tree(d):
    return {str(p.relative_to(d)): p.read_bytes() for p in sorted(Path(d).rglob("*")) if p.is_file()}


class Setup(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.v = Path(self.tmp.name).resolve() / "vault"
        self.v.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_plan_writes_nothing(self):
        r = run(SETUP, "plan", cwd=self.v)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ADD ", r.stdout)
        self.assertEqual(tree(self.v), {})

    def test_apply_then_rerun_is_a_no_op(self):
        r = run(SETUP, "apply", cwd=self.v)
        self.assertEqual(r.returncode, 0, r.stderr)
        first = tree(self.v)
        self.assertIn("vault-settings.yaml", first)
        self.assertIn(".gitignore", first)
        self.assertNotIn("gitignore", first)
        self.assertNotIn(b"{{setup_date}}", b"".join(first.values()))
        r = run(SETUP, "apply", cwd=self.v)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("ADDED", r.stdout)
        self.assertEqual(tree(self.v), first)
        self.assertFalse(list(self.v.rglob(".setup-*")), "temp files left behind")

    def test_existing_files_are_never_overwritten(self):
        (self.v / "CLAUDE.md").write_text("mine\n")
        (self.v / "Inbox").mkdir()
        (self.v / "Inbox" / "idea.md").write_text("an idea\n")
        r = run(SETUP, "apply", cwd=self.v)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, r"KEEP\s+CLAUDE\.md")
        self.assertEqual((self.v / "CLAUDE.md").read_text(), "mine\n")
        self.assertEqual((self.v / "Inbox" / "idea.md").read_text(), "an idea\n")

    def test_a_renamed_folder_gets_the_starter_files_not_a_second_folder(self):
        (self.v / "vault-layout.yaml").write_text("people: Team\nprojects: Work\nseeds: Projects/Seeds\n")
        r = run(SETUP, "apply", cwd=self.v)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, r"ADDED\s+Team/CLAUDE\.md")
        self.assertFalse((self.v / "People").exists(), r.stdout)
        self.assertTrue((self.v / "Work" / "example-project" / "example-project.md").is_file(), r.stdout)
        self.assertTrue((self.v / "Projects" / "Seeds" / "example-seed.md").is_file(), r.stdout)
        self.assertFalse((self.v / "Work" / "Seeds").exists(), r.stdout)

    def test_a_rename_out_of_the_vault_is_not_followed(self):
        (self.v / "vault-layout.yaml").write_text("people: ../elsewhere\n")
        r = run(SETUP, "apply", cwd=self.v)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.v / "People" / "CLAUDE.md").is_file(), r.stdout)
        self.assertFalse((self.v.parent / "elsewhere").exists())

    def test_same_tolerates_the_stamped_date_only(self):
        run(SETUP, "apply", cwd=self.v)
        seed = self.v / "Projects/Seeds/example-seed.md"
        seed.write_text(re.sub(r"created: \d{4}-\d{2}-\d{2}", "created: 2020-01-02", seed.read_text()))
        self.assertRegex(run(SETUP, "plan", cwd=self.v).stdout, r"SAME\s+Projects/Seeds/example-seed\.md")
        seed.write_text(seed.read_text() + "my line\n")
        self.assertRegex(run(SETUP, "plan", cwd=self.v).stdout, r"KEEP\s+Projects/Seeds/example-seed\.md")

    def test_a_file_in_the_way_is_blocked_and_the_rest_still_lands(self):
        (self.v / "Daily").write_text("not a folder\n")
        r = run(SETUP, "apply", cwd=self.v)
        self.assertEqual(r.returncode, 1)
        self.assertRegex(r.stdout, r"BLOCKED\s+Daily/CLAUDE\.md")
        self.assertEqual((self.v / "Daily").read_text(), "not a folder\n")
        self.assertTrue((self.v / "Inbox/CLAUDE.md").is_file())

    def test_a_link_out_of_the_vault_is_blocked(self):
        outside = self.v.parent / "outside"
        outside.mkdir()
        (self.v / "People").symlink_to(outside)
        r = run(SETUP, "apply", cwd=self.v)
        self.assertEqual(r.returncode, 1)
        self.assertRegex(r.stdout, r"BLOCKED\s+People/CLAUDE\.md")
        self.assertEqual(list(outside.iterdir()), [])

    def test_a_crashed_run_resumes(self):
        run(SETUP, "apply", cwd=self.v)
        full = tree(self.v)
        (self.v / "Onboarding/vault-conventions.md").unlink()
        (self.v / "Resources/templates/.setup-dead.tmp").write_text("half")  # what a kill mid-write leaves
        r = run(SETUP, "apply", cwd=self.v)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, r"ADDED\s+Onboarding/vault-conventions\.md")
        self.assertEqual(r.stdout.count("ADDED"), 1)
        self.assertEqual(set(tree(self.v)) - {"Resources/templates/.setup-dead.tmp"}, set(full))

    def test_write_new_never_replaces(self):
        f = self.v / "a.md"
        f.write_text("old")
        self.assertFalse(setup_mod.write_new(f, "new"))
        self.assertEqual(f.read_text(), "old")

    def test_home_and_root_are_refused(self):
        for target in (str(Path.home()), "/"):
            r = run(SETUP, "apply", "--vault", target, cwd=self.v)
            self.assertEqual(r.returncode, 3, target)
        self.assertEqual(run(SETUP, "apply", cwd=self.v, env={"VAULT_ROOT": str(Path.home())}).returncode, 3)

    def test_missing_vault_folder_and_bad_usage(self):
        self.assertEqual(run(SETUP, "apply", "--vault", str(self.v / "nope"), cwd=self.v).returncode, 3)
        self.assertEqual(run(SETUP, "wipe", cwd=self.v).returncode, 2)
        self.assertEqual(run(SETUP, cwd=self.v).returncode, 2)
        self.assertEqual(tree(self.v), {})

    def test_notes_folder_inside_a_code_repo_does_not_set_up_the_repo(self):
        repo = self.v
        (repo / ".git").mkdir()
        notes = repo / "notes"
        notes.mkdir()
        r = run(SETUP, "apply", cwd=notes)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((notes / "vault-settings.yaml").is_file())
        self.assertFalse((repo / "vault-settings.yaml").exists())

    def test_run_from_a_subfolder_finds_the_vault(self):
        run(SETUP, "apply", cwd=self.v)
        r = run(SETUP, "plan", cwd=self.v / "Inbox")
        self.assertIn(f"vault {self.v}:", r.stdout)
        self.assertNotIn("ADD ", r.stdout)

    def test_settings_notes(self):
        run(SETUP, "apply", cwd=self.v)
        self.assertNotIn("NEW KEY", run(SETUP, "plan", cwd=self.v).stdout)
        (self.v / "vault-settings.yaml").write_text("schema: 1\npush.comand: x\n")
        out = run(SETUP, "plan", cwd=self.v).stdout
        self.assertRegex(out, r"UNKNOWN\s+vault-settings\.yaml: push\.comand")
        self.assertRegex(out, r"NEW KEY\s+vault-settings\.yaml: push\.command")
        (self.v / "vault-layout.yaml").write_text("inbox: In\nrecipes: Recipes\n")
        out = run(SETUP, "plan", cwd=self.v).stdout
        self.assertRegex(out, r"NEW KEY\s+vault-layout\.yaml: daily")
        self.assertNotIn("recipes", out)

    def test_garbage_settings_file_fails_loud(self):
        run(SETUP, "apply", cwd=self.v)
        (self.v / "vault-settings.yaml").write_text("\x00\x01 no separator here\n")
        r = run(SETUP, "plan", cwd=self.v)
        self.assertEqual(r.returncode, 2)
        self.assertIn("cannot read vault-settings.yaml", r.stderr)


class Starter(unittest.TestCase):
    """The starter vault follows the rules its own conventions page states."""

    notes = [p for p in STARTER.rglob("*.md")]

    def test_every_wikilink_resolves(self):
        names = {p.stem for p in self.notes}
        for p in self.notes:
            body = re.sub(r"```.*?```", "", p.read_text(), flags=re.S)
            body = re.sub(r"`[^`\n]*`", "", body)
            for link in re.findall(r"\[\[([^\]|#]+)", body):
                self.assertIn(link, names, f"{p.relative_to(STARTER)} links to missing [[{link}]]")

    def test_frontmatter_and_no_h1(self):
        for p in self.notes:
            if p.name in ("CLAUDE.md", "README.md"):
                continue
            text = p.read_text()
            rel = p.relative_to(STARTER)
            self.assertTrue(text.startswith("---\n"), rel)
            fm = text.split("---\n")[1]
            self.assertRegex(fm, r"(?m)^created: (\{\{date\}\}|\{\{setup_date\}\})$", rel)
            self.assertRegex(fm, r"(?m)^tags: \[.*\]$", rel)
            self.assertRegex(fm, r"(?m)^status: (seed|growing|evergreen|archived|open|done)$", rel)
            self.assertRegex(fm, r"(?m)^domain: (work|personal|both)$", rel)
            self.assertNotRegex(text, r"(?m)^# ", rel)

    def test_templates_start_at_the_status_kit_context_names_for_their_kind(self):
        out = run(KIT, "context", "new-note", cwd=STARTER).stdout
        line = next(l for l in out.splitlines() if l.strip().startswith("status:"))
        for kind in ("person", "task", "concept", "note"):
            want = re.search(rf"(\w+) for a {kind} note", line) or re.search(r"(\w+) for any other note", line)
            fm = (STARTER / "Resources/templates" / f"{kind}.md").read_text().split("---\n")[1]
            self.assertIn(f"status: {want.group(1)}\n", fm, kind)

    def test_settings_files_hold_only_known_keys_and_match_defaults(self):
        defaults = setup_mod.kit.parse_flat(PLUGIN / "lib/defaults.yaml")
        s = setup_mod.kit.parse_flat(STARTER / "vault-settings.yaml")
        lay = {"layout." + k: v for k, v in setup_mod.kit.parse_flat(STARTER / "vault-layout.yaml").items()}
        self.assertEqual(set(s) | set(lay), set(defaults))
        for k, v in lay.items():
            self.assertEqual(v, defaults[k], k)
        for k, v in s.items():
            if k != "notes.required_fields":  # the starter turns the domain gate on; the bare kit does not
                self.assertEqual(v, defaults[k], k)

    def test_every_layout_folder_exists_in_the_starter(self):
        for k, v in setup_mod.kit.parse_flat(STARTER / "vault-layout.yaml").items():
            self.assertTrue((STARTER / v).is_dir(), f"{k}: {v}")

    def test_every_root_folder_has_a_guide(self):
        for d in STARTER.iterdir():
            if d.is_dir() and not d.name.startswith("."):
                self.assertTrue((d / "CLAUDE.md").is_file(), d.name)

    def test_kit_reads_a_set_up_vault(self):
        with tempfile.TemporaryDirectory() as t:
            run(SETUP, "apply", cwd=t)
            r = run(KIT, "context", "ingest", cwd=t)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("notes.required_fields = domain  [vault-settings.yaml]", r.stdout)
            self.assertIn("people = People  [vault-layout.yaml]", r.stdout)
            self.assertIn("domain: <required by this vault>", r.stdout)
            self.assertNotIn("frontmatter for a new note", run(KIT, "context", "push", cwd=t).stdout)


if __name__ == "__main__":
    unittest.main(verbosity=1)
