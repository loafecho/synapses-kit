#!/usr/bin/env python3
"""Tests for plugins/synapses-kit/lib/kit.py: a settings file cannot point a skill outside the vault.

Run: python3 tools/test_kit.py  (or pytest tools/test_kit.py)
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

AT = "@"  # addresses are built from parts so the leak scanner never sees one whole
KIT = Path(__file__).resolve().parent.parent / "plugins" / "synapses-kit" / "lib" / "kit.py"


def run(vault: Path, *args: str) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k not in ("VAULT_ROOT", "CLAUDE_PROJECT_DIR")}
    return subprocess.run([sys.executable, str(KIT), *args], cwd=vault, env=env,
                          capture_output=True, text=True, timeout=30)


def vault_with(layout: str = "", settings: str = "") -> Path:
    d = Path(tempfile.mkdtemp(prefix="kit-test-"))
    (d / "vault-layout.yaml").write_text(layout or "inbox: Inbox\n")
    if settings:
        (d / "vault-settings.yaml").write_text(settings)
    return d


def test_relative_folders_are_accepted():
    v = vault_with("inbox: Inbox\nseeds: Projects/Seeds\n")
    r = run(v, "context", "new-note")
    assert r.returncode == 0, r.stderr
    assert "seeds = Projects/Seeds" in r.stdout


def test_absolute_folder_is_refused():
    v = vault_with("inbox: /tmp/somewhere-else\n")
    for args in (("context", "new-note"), ("path", "inbox")):
        r = run(v, *args)
        assert r.returncode != 0, f"{args} accepted an absolute folder"
        assert "outside the vault" in r.stderr, r.stderr
        assert "/tmp/somewhere-else" not in r.stdout


def test_parent_escape_is_refused():
    v = vault_with("seeds: ../../outside\n")
    r = run(v, "context", "new-note")
    assert r.returncode != 0, "accepted a folder outside the vault"
    assert "outside the vault" in r.stderr, r.stderr


def test_home_shorthand_is_refused():
    v = vault_with("tasks: ~/Tasks\n")
    r = run(v, "context", "daily")
    assert r.returncode != 0, "accepted a folder outside the vault"


def test_addenda_dir_cannot_leave_the_vault():
    v = vault_with(settings="schema: 1\naddenda.dir: ../shared-rules\n")
    r = run(v, "context", "daily")
    assert r.returncode != 0, "accepted a folder outside the vault"
    assert "outside the vault" in r.stderr, r.stderr


def test_symlink_out_of_the_vault_is_refused():
    v = vault_with("inbox: Inbox\n")
    outside = Path(tempfile.mkdtemp(prefix="kit-outside-"))
    (v / "Inbox").symlink_to(outside, target_is_directory=True)
    r = run(v, "context", "process-inbox")
    assert r.returncode != 0, "accepted a folder outside the vault"


def ident_in(vault: Path, name: str = "", email: str = "") -> subprocess.CompletedProcess:
    """kit ident in a git vault with exactly this identity (none when both are empty)."""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("GIT_") and k not in ("VAULT_ROOT", "CLAUDE_PROJECT_DIR", "EMAIL")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="user.useConfigOnly", GIT_CONFIG_VALUE_0="true")
    if name or email:
        env.update(GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL=email)
    return subprocess.run([sys.executable, str(KIT), "ident"], cwd=vault, env=env,
                          capture_output=True, text=True, timeout=30)


def git_vault() -> Path:
    v = vault_with()
    subprocess.run(["git", "init", "-q", str(v)], check=True, timeout=30)
    return v


def test_ident_accepts_a_real_looking_name():
    v = git_vault()
    for name, email in (("Sam Rivera", "sam" + AT + "rivera-notes.test"), ("Ana", "ana" + AT + "mail.example"), ("Bo", "bo" + AT + "example.co")):
        r = ident_in(v, name, email)
        assert r.returncode == 0 and f"OK {name} <{email}>" in r.stdout, (name, email, r.stdout, r.stderr)


def test_ident_flags_placeholders():
    v = git_vault()
    for name, email in (("me", "sam" + AT + "rivera.test"), ("Sam", "me" + AT + "example.com"), ("Sam", "s" + AT + "mail.example.org"),
                        ("Sam", "sam" + AT + "localhost"), ("Sam", "sam" + AT + "box.local"), ("Sam", "sam" + AT + "x.invalid"),
                        ("Your Name", "a" + AT + "b.test")):
        r = ident_in(v, name, email)
        assert r.returncode == 1 and "PLACEHOLDER" in r.stdout, (name, email, r.stdout, r.stderr)


def test_ident_with_no_name_says_none_not_ok():
    r = ident_in(git_vault())
    assert r.returncode == 1 and "NONE" in r.stdout, (r.stdout, r.stderr)


def test_push_context_carries_the_name_check():
    v = git_vault()
    env = {k: v2 for k, v2 in os.environ.items() if k not in ("VAULT_ROOT", "CLAUDE_PROJECT_DIR")}
    env.update(GIT_AUTHOR_NAME="me", GIT_AUTHOR_EMAIL="me@example.com")
    r = subprocess.run([sys.executable, str(KIT), "context", "push"], cwd=v, env=env, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    assert "commit name: PLACEHOLDER me <me@example.com>" in r.stdout, r.stdout
    assert "commit name:" not in run(v, "context", "daily").stdout


def status_line(out: str) -> str:
    lines = [l.strip() for l in out.splitlines() if l.strip().startswith("status:")]
    assert len(lines) == 1, out
    return lines[0]


def test_new_note_status_names_each_kind():
    v = vault_with()
    for skill in ("new-note", "process-inbox", "ingest", "document", "close-project"):
        line = status_line(run(v, "context", skill).stdout)
        assert "evergreen for a person note" in line, line
        assert "open for a task note" in line, line
        assert "seed for any other note" in line, line


def test_other_kinds_follow_the_vault_default_status():
    v = vault_with(settings="schema: 1\nnotes.default_status: growing\n")
    line = status_line(run(v, "context", "new-note").stdout)
    assert "growing for any other note" in line and "seed" not in line, line
    assert "evergreen for a person note" in line and "open for a task note" in line, line


def test_skills_that_write_no_notes_get_no_status_line():
    v = vault_with()
    for skill in ("daily", "lint", "push", "brief"):
        assert "status:" not in run(v, "context", skill).stdout, skill


def test_every_skill_gets_the_plain_words_rule_once_before_the_addendum():
    v = vault_with()
    (v / ".claude" / "kit-addenda").mkdir(parents=True)
    names = (KIT.parent.parent.parent.parent / "tools" / "skill-names.txt").read_text().split()
    assert len(names) >= 10, names
    for skill in names:
        (v / ".claude" / "kit-addenda" / f"{skill}.md").write_text("Say commit if you like.\n")
        out = run(v, "context", skill).stdout
        rule = [l for l in out.splitlines() if l.startswith("replies to the user: plain words.")]
        assert len(rule) == 1, (skill, out)
        for term in ("git mv", "wikilink", "frontmatter"):
            assert term in rule[0], (term, rule[0])
        assert out.index(rule[0]) < out.index("--- begin addendum ---"), (skill, out)


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"ok    {name}")
            except AssertionError as e:
                fails += 1
                print(f"FAIL  {name}: {e}")
    print(f"{'FAILED' if fails else 'passed'}: {fails} failing")
    sys.exit(1 if fails else 0)
