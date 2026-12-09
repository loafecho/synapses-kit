---
name: push
description: >-
  Use when the user says "push", "sync the vault", "commit and push", or asks what is uncommitted in the vault. Bare sync only.
---

## Step 0: load this vault's context

Run this first and keep its output in mind for every step below:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/kit.py" context push
```

It prints the vault root, the settings (including `push.command`), and the vault owner's addendum for this skill if there is one. The addendum is the owner's own rules: follow it, and where it conflicts with this file, it wins.

## Workflow

1. **Status.** `git -C <vault> status --short`. If git answers that the folder is not a repository, go to "A vault that has never been pushed" first.

2. **Pick the files.** Land only files this session changed. If the vault is shared with other sessions or tools, leave their files alone. If nothing is yours, there is nothing to land: skip step 4 but still do every other step, including any the addendum adds. Review the diff first: `git -C <vault> diff -- <paths>`.

3. **Write the message** in vault terms, not code terms: name the action (Add, Update, Create, Process, Reorganize, Archive) and the notes involved. "Add daily note 2026-04-03, process 2 inbox items". Never "feat:" or "fix:". If the user gave a message, use theirs.

4. **Land.**
   - If `push.command` is set, say which command you are about to run, then run it with the message and the paths, each argument quoted: `<push.command> -m "<message>" -- <path> <path> ...`. It owns committing and pushing. Report what it prints.
   - Otherwise, check the name first, then land by explicit path only:
     - **Name check.** Step 0 printed a `commit name:` line. If it did not (the vault had no git yet), or you changed the name since, run `python3 "${CLAUDE_PLUGIN_ROOT}/lib/kit.py" ident` for a fresh one. `OK` means commit under that name; don't second-guess it. `PLACEHOLDER` or `NONE` means don't commit yet: show the user the name and email it printed, and ask what to put on their commits. See "Setting the name" below.
     - `git -C <vault> add -- <path> <path> ...`
     - `git -C <vault> commit -m "<message>" -- <path> <path> ...`
     - `git -C <vault> push` (the first time on a branch: `git -C <vault> push -u origin <branch>`)
   - Never `git add -A`, `.` or `-u`, never `commit -a`, and never bypass a pre-commit hook. If a hook blocks the commit, fix what it names and try again.
   - If the push is rejected as non-fast-forward, do not pull, rebase or merge. Say so and leave the commit local.
   - **Never rewrite what is already backed up.** No `git push --force` or `--force-with-lease`, no `+` refspecs, and no `commit --amend`, `rebase` or `reset` of a commit the remote already has. The backup is the user's history; replacing it can lose notes. That holds even to fix a wrong name: see "A wrong name on commits already pushed".

5. **Report:** what landed (or "clean"), the commit or whatever `push.command` returned, and the name and email on the commit, read back with `git -C <vault> log -1 --format='%an <%ae>'`.

## A vault that has never been pushed

A new vault can be missing three things. Handle them in this order, and tell the user about each one you met in plain words, not as a git error.

- **No repository.** The user asked to push, so run `git -C <vault> init -b main` and say that you did. Every file is new to git here, so the first commit takes the whole vault: list the files with `git -C <vault> ls-files --others --exclude-standard` and add them by path as in step 4. Before that first commit, read the list: if a file looks like a key or a password store (`.env`, `*.pem`, `*.key`, `id_rsa`, a credentials export), leave it out, say so, and ask the user what to do with it.
- **No name and email.** If the commit stops with "Please tell me who you are", or the name check in step 4 found a placeholder, ask the user for the name and email to put on their commits, then follow "Setting the name". Never make one up, never take an address from somewhere else, and never report a name you did not check with `git -C <vault> log -1 --format='%an <%ae>'`.
- **Nowhere to push to.** If `git -C <vault> remote` prints nothing, make the commit anyway and do not run `git push`. Then say: the notes are saved in git on this machine and are not backed up anywhere yet. To back them up, the user creates an empty **private** repository at a git host of their choice and gives you its address; you then run `git -C <vault> remote add origin <address>` and `git -C <vault> push -u origin <branch>`. Do not create a repository for them and never make one public.

## Setting the name

Set the name and email the user gave for this vault only: `git -C <vault> config user.name "..."` and `git -C <vault> config user.email "..."`. Then run `kit.py ident` again.

If it still shows the old name (an `OK` line with the user's name means it worked), a setting on this computer overrides the vault's. Don't ask the user to change their computer. Put their name on each commit yourself, in the same command: `GIT_AUTHOR_NAME="..." GIT_AUTHOR_EMAIL="..." GIT_COMMITTER_NAME="..." GIT_COMMITTER_EMAIL="..." git -C <vault> commit ...`, with the values from `git -C <vault> config user.name` and `user.email`. Tell the user in one plain sentence that their computer has a name setting of its own, and that backups from this vault use the name they gave.

## A wrong name on commits already pushed

If commits the remote already has carry a wrong name, set the right one as in "Setting the name", so every commit from now on carries it. Leave the pushed commits as they are. Tell the user that the earlier backups keep the old name, and that this does no harm: their notes are all there. Changing the name on them would mean replacing the backup's history, which this skill never does.

That holds even if the user then says "yes, do it", "go ahead" or "fix the old ones too". Don't rewrite, rebase, amend or force-push, and don't do it "carefully" with a copy first. Say once that `/push` doesn't rewrite backups, and leave it there.
