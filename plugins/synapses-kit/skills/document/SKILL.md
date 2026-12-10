---
name: document
description: >-
  Use when the user asks whether anything from this conversation should be written to the vault, or names something to capture ("should any of this go in the vault?", "log that decision", "don't let me lose the thread on X", "bank where we are"). Decides what is worth keeping and writes only that; the usual answer is nothing. Not a bare sync ("commit and push") and not a new note on a topic (new-note).
---

## Step 0: load this vault's context

Run this first and keep its output in mind for every step below:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/kit.py" context document
```

It prints the vault root, the settings, the folder for each location (`projects`, `seeds`, `tasks`, `people`, `context`, `concepts`, `sources`, ...), and the vault owner's addendum for this skill if there is one. The addendum is the owner's own rules: follow it, and where it conflicts with this file, it wins. Use the printed folders, never guessed ones.

## What this is for

A doc check on the conversation so far. Most conversations produce **nothing to write**, and that is the expected result, not a failure. Notes get written as work happens and code has its own commit history; this skill catches only what would otherwise be lost.

The burden of proof is on writing, not on silence. If you can't name a search someone would run later that this note would answer, don't write it.

## The bar: what passes

A candidate must clear one of these or it is dropped.

- **Project state change** that the project's log doesn't hold yet: a decision landed, a workstream changed direction, something happened with the outside world (a call, an email, a contract, a release, an incident).
- **Pickup work.** The conversation is ending with concrete, ordered next steps, and the assistant is holding state the user isn't (where things stopped, a blocker's details, a rollback point, which step is next). A one-line next step can't carry that.
- **New person** who will come up again and has no note in `people`.
- **A fact about the user's world** (health, legal, money, home, relationships, how a system is set up) that would otherwise live only in memory.
- **Reusable pattern**: a technique or decision rule that will apply to later work.
- **Structural change to the vault**: a new folder, template or convention. The vault's own guide files must say so in the same pass.
- **Concept update**: the conversation sharpened, extended or contradicted a claim on an existing page in `concepts`. Touching the topic isn't enough; a claim has to move.
- **Raw artifact**: a transcript or full text worth keeping word for word.
- **Non-obvious state of a running system**: a setting, an access rule or a gotcha nobody could see from the code.

## The bar: what fails

- **Already captured.** A note, a project log or a recent vault commit records it. Check before writing.
- **Visible in a commit.** A clear commit message is the documentation for a code change.
- **Routine housekeeping.** Ran tests, fixed a typo, reformatted, synced.
- **Looking around.** Files read, searches run, pages fetched, with no lasting finding.
- **Talk about the conversation.** "We discussed X" is not an entry. The decision or the fact is.
- **Wishes.** "Might be nice to" is not pickup work. Ordered next steps with state are.
- **Unsure.** Drop it. A lean vault beats a complete one.

## Secrets

Apply this before writing anything.

| Kind | Rule |
|---|---|
| Real secrets: API keys, tokens, passwords, private keys | **Never in the vault.** Say that one was seen and that it belongs in a secret store. Write the note without it. |
| Identifiers a note needs to make sense: a hostname in a network map, a sheet id in a task | Fine when the note doesn't work without it. |
| Identifiers that are only where the work happened | Use a placeholder: "the address in the ssh config", not the address. |

The test is whether the note still teaches what it must with the value replaced. A real secret never passes that test.

## Workflow

1. **Survey.** The conversation is the main source. Pull out what was decided (not what was discussed), what changed in the world, and what was found out. Then check what is already written:
   - `git -C <vault> log --since="6 hours ago" --pretty="%h %s"`
   - the log and the note of any project the conversation touched
   - any existing note for a person, concept or system that came up

2. **Apply the bar** to each piece. Passes one bullet and fails none: a candidate. Anything else: dropped. At most 3 candidates of one kind; more means the bar slipped. Different kinds (a log entry, a task, a person) can sit side by side, each on its own merit.

3. **Verdict**, short, in one of three shapes:

   > **Nothing to capture.** One-line reason.

   > **One thing.** What, where it goes, which bar it clears. **Go?**

   > **Two or three things, ranked.** ... **Go (all / pick)?**

   If the user already said to write what clears the bar, give the verdict and carry on to step 4 in the same turn. Otherwise stop here and wait.

4. **Write on one approval**, everything approved in one pass, no per-item questions:
   - **Project state**: a dated entry at the top of the project's log in `projects/<slug>/`, newest first. A project that is still a single note in `seeds` gets the entry in that note.
   - **Pickup work**: a note in `tasks` with the vault's usual frontmatter, a "Context at pickup" section holding the least the next session needs, and an ordered `- [ ]` checklist. Point the project's next-step line at it with a wikilink.
   - **New person**: a note in `people`, one line on who they are and why they matter.
   - **Fact**: the existing note in `context` that fits, else a short new one there.
   - **Something that happened with no other home** (a repair, a purchase, an account change, an incident with no project): an entry under `## Log` in today's note in `daily`. If the note doesn't exist yet, create it from `<templates>/daily.md` with `{{date}}` and `{{day}}` filled in (no template: frontmatter `created`, `tags: [daily]`, `status: seed`, then a single `## Log` section; an older template with more sections: write under its `## Log`). A bold one-line summary, then the facts in the user's own numbers. If a project or an existing `context` note covers it, write it there instead, not in both. A to-do in it is never written as a `- [ ]` box in the daily note; offer to make it a task note.
   - **Pattern**: `context` if it is knowledge; the vault's guide file if it is a vault-wide rule.
   - **Concept update**: edit the page in `concepts`, add a dated line saying what shifted, and link the evidence. Never settle a contradiction yourself: show both sides to the user.
   - **Raw artifact**: a file in `sources`, with no analysis added to it.

   Match what is already there: frontmatter shape, kebab-case filenames, wikilinks, existing tags.

5. **Report** each file written and why, or the one-line reason nothing was.

## Rules

- No empty placeholder notes.
- One verdict, one approval, one pass.
- Don't document this run of the skill.
- Don't repeat what a commit message says.
- Never commit or push. Saving to git is `/push`'s job; say that the notes are written but not yet saved.
- Use only what the conversation or the vault holds. Never fill a gap with a guess.
- Write for finding it later, not for completeness.

## Check before giving the verdict

1. **Finding it later.** Would someone searching the vault in six months lose something real without this? "No" or "not sure" means drop it.
2. **Picking it up.** If a fresh session started tomorrow, could it resume from what the vault already holds? If not, name what is missing and where it belongs.

A conversation that stops mid-task almost always has pickup state worth banking. One that finished its work usually has nothing.
