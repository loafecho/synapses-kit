---
name: setup
description: >-
  Use when the user wants to set up a new notes vault with synapses-kit, or check an existing one against the kit's starter ("set up my vault", "set up synapses-kit here", "is my vault missing anything", "what changed in the starter"). Adds missing starter folders, guide files, templates and settings; never overwrites. Not for filing notes (process-inbox) or reviewing them (reflect, lint).
---

## What this does

Puts the kit's starter vault into the current folder: the folder layout, a guide file per folder, note templates, the conventions page, two settings files and three example notes (a project with its log and links in `Projects/example-project/`, a seed in `Projects/Seeds/example-seed.md`, a topic page in `Context/concepts/capture-then-file.md`). It adds only what is missing. A file that already exists is never changed, renamed or removed, so running it on a vault that is already in use is safe, and running it again later is how the user checks their vault against a newer starter.

## Workflow

1. **Plan.** Run this from the folder the user wants as their vault. It writes nothing:

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/lib/setup.py" plan
   ```

   Each line is one file: `ADD` (missing, would be created), `SAME` (already there, unchanged), `KEEP` (already there, different: the user's own, left alone), `BLOCKED` (something is in the way). The last line names the folder it treats as the vault.

   - Exit 3 means it found no folder to set up, or was pointed at the home folder. Ask the user which folder is the vault and pass it: `plan --vault <folder>`.
   - Check the vault folder it printed is the one the user means before going on. If it is not, stop and ask.

2. **Decide whether to ask.**
   - Every line is `ADD` and the folder held no notes before: go straight to step 3.
   - Anything else (the folder already has notes, or some lines say `KEEP` or `BLOCKED`): show the user the counts and the `ADD` list, say that nothing existing will be touched, and wait for a yes.

3. **Apply.**

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/lib/setup.py" apply
   ```

   Use the same `--vault` as in step 1 if you passed one. Report its last line. If it exits 1, list the `BLOCKED` lines with their reasons; the rest was still added.

4. **Git.** If setup printed that the folder is not a git repository, tell the user that `/push` needs one and offer to run `git init -b main` in the vault folder. Run it only on a yes. Don't commit, add a remote or push: that is the user's call, and `/push` does it when they ask.

5. **Settings notes.** If the output has `NEW KEY` or `UNKNOWN` lines, explain each in a sentence. A `NEW KEY` needs no action: the kit uses its default until the user sets it. An `UNKNOWN` key is usually a typo in `vault-settings.yaml`; offer to fix it, and change it only on a yes.

6. **Name.** If `owner.name` in `vault-settings.yaml` still says `the user`, ask what name the skills should use for them in what they write. On an answer, change that one line. If they skip the question, leave it.

7. **Say what was made**, from the `ADD` lines, not from memory: the folders, and each example note by its path (the example project, the example seed and the example topic page). Users go looking for what setup promised, so name all three; don't round them down to "an example project".

8. **Tell the user what to do next**, in three lines or fewer: read `Onboarding/getting-started.md`, try `/daily`, and move the example notes to the archive folder once they have notes of their own.

## On a re-run

Nothing is added that already exists. Tell the user what the lines mean for them:

- `KEEP` files are theirs. If they want the starter's newer version of one, they can compare the two by hand; the starter copy is in `${CLAUDE_PLUGIN_ROOT}/starter/`. Never copy it over theirs.
- `ADD` lines are files the starter gained since they set up, or ones they removed. Ask before adding files they may have removed on purpose (the example project, for one).

## Rules

- Never overwrite, rename, move or delete a file in the user's vault. `setup.py` is the only thing that writes, and it only creates.
- Never run `apply` in the home folder or a folder the user did not name as their vault.
- Don't edit the user's settings files during setup except to fix an `UNKNOWN` key they agreed to, or to set `owner.name` to the name they gave.
- Don't invent notes. The starter's example files are the only content setup brings.
