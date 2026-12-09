#!/usr/bin/env python3
"""Tests for plugins/synapses-kit/lib/kit.py: a settings file cannot point a skill outside the vault.

Run: python3 tools/test_kit.py  (or pytest tools/test_kit.py)
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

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
