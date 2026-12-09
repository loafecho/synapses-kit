---
name: lint
description: >-
  Use when the user asks what is stale, drifting or contradictory in their notes, or wants a content health pass ("lint the vault", "what's out of date", "any broken links?"). Reports contradictions, stale claims, orphans, missing concept pages and broken wikilinks. Report only: it never edits. Not a review of projects and tasks.
---

## Step 0: load this vault's context

Run this first and keep its output in mind for every step below:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/kit.py" context lint
```

It prints the vault root, the settings, the folder for each location (`concepts`, `context`, `daily`, `inbox`, `sources`, `templates`, ...), and the vault owner's addendum for this skill if there is one. The addendum is the owner's own rules: follow it, and where it conflicts with this file, it wins. Use the printed folders, never guessed ones.

## What this is

An audit of what the notes say. The output is a report and nothing else: no edits, no new notes, no fixes. The user decides what to act on.

The burden of proof is on the finding: if one is unclear, drop it. Every finding that holds goes in the report, however many there are. Never cap, sample or drop findings to keep the report short. Length comes from the number of findings, not from the words spent on each: findings of one kind in one folder share a line that gives the folder, the count and the notes.

## What counts

- **Contradiction.** Two notes on the same ground whose claims conflict, so that reading one then the other would mislead. Look hardest between pages in `concepts` and the notes they are built on.
- **Stale claim.** A page whose evidence has moved on without it. Old is not stale. Old and overtaken is.
- **Orphan.** Nothing links to it, and it is not the kind of note that stands alone.
- **Missing concept page.** A topic that 3 or more notes point at, with no page in `concepts` to anchor it.
- **Broken wikilink.** `[[target]]` that matches no file anywhere in the vault.

## What doesn't

- Two notes on one topic from different angles, scopes or time periods. That is not a contradiction.
- Daily notes, inbox captures, sources, clips, transcripts and project logs with no incoming links. They stand alone by nature.
- A topic mentioned once or twice.
- An old note that is still right.
- Anything unclear.

## Workflow

1. **Survey.** List every markdown note under the vault root, skipping `.git`, hidden folders and `templates`. Build the link map in one pass: every `[[...]]` in every note, with `|alias` and `#heading` stripped. From it get each note's outgoing links and the count of incoming links per target. Wikilinks match by filename anywhere in the vault, so compare on the bare name.

2. **Broken wikilinks.** Every link target with no matching file. Report each with the note it sits in.

3. **Missing concept pages.** Unresolved targets that 3 or more different notes link to. Report the topic and the notes.

4. **Orphans.** Notes with zero incoming links, minus the stand-alone kinds listed above and minus the vault's own guide and index files. What is left is usually a synthesis or analysis note nothing connects to.

5. **Stale claims.** For each page in `concepts` (or any note that summarizes others), find when it was last checked against its sources: the `reconciled:` frontmatter date if it has one, otherwise the date of its last commit (`git log -1 --format=%as -- <file>`), otherwise its modified time. A note it links to, or that links to it, changed after that date makes it a candidate. Name the page and the newer note. Do not judge here whether the page is wrong.

6. **Contradictions.** For each page in `concepts`, read it, the notes it links to and the notes that link to it. A candidate is a pair of claims that cannot both be true.

7. **Second look, for steps 5 and 6 only.** Before any stale-claim or contradiction candidate goes in the report, try to knock it down with a fresh read of just the two notes, by a helper if you can spawn one, otherwise yourself. Reasons to drop it: different time periods, one note marked historical, different scope, the newer note supports the claim, the page already says it. A candidate with a good reason against it is dropped. Steps 2 to 4 are mechanical and need no second look.

8. **Report**, grouped, in the order below, which runs from what misleads the user most to what is cheapest to fix. Inside a group, put the finding that does the most harm first. Each finding is the note and one short line of action, about 25 words at most: no account of how it was found, no restating what the notes say beyond the clash itself. Leave out any group with nothing in it. When the report runs past a screen, open it with one line of counts per group.

   ```
   ## Contradictions
   - <note-a> vs <note-b>
     → reconcile: A says X, B says not X

   ## Stale claims
   - <page> (last checked <date>)
     → re-check against <newer note> (<date>)

   ## Orphans
   - <note>
     → link it from <likely home>, or retire it

   ## Missing concept pages
   - "<topic>", linked from <note>, <note>, <note>
     → create <concepts>/<topic>.md

   ## Broken wikilinks
   - <note> → [[target]] matches nothing
   ```

   If every group is empty, the whole report is one line: `Vault content is clean: nothing to flag.`

9. **Stop.** Don't edit, don't write notes, don't fix links.

## Rules

- Report only. Not even a scratch note.
- One report, no question per finding.
- Every real finding, each said once and briefly. A clean run is one line.
- If a step could not run (a command failed, a folder is missing), say "DID NOT RUN" for that group. Never leave it out as if it were clean.
