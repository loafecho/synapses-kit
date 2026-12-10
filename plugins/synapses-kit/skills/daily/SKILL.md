---
name: daily
description: >-
  Use when the user wants to start their day or see what is waiting ("good morning", "what's on today", "what's due"), or to log something to today's note ("log this", "add this to today's note", "what did I do yesterday"). Notes on other topics use new-note.
---

## Step 0: load this vault's context

Run this first and keep its output in mind for every step below:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/kit.py" context daily
```

It prints the vault root, the folder for each location (`daily`, `inbox`, `tasks`, `templates`), and the vault owner's addendum for this skill if there is one. The addendum is the owner's own rules: follow it, and where it conflicts with this file, it wins. Use the printed folders, never guessed ones.

## What the daily note is

A log, not a form. Today's note holds short entries about things that happened and have no better home: a repair, a purchase, an account detail, an incident, a lesson learned. It is created when the first entry is written. A day with nothing logged has no note, and that is normal.

Work on a project goes in that project's log. A to-do goes in `<tasks>` as its own note, never only in a daily note. The daily note is how those loose things stay findable later by searching the vault.

## Workflow

1. **Today's date.** `date +%Y-%m-%d` and `date +%A`. Today's note is `<daily>/<YYYY-MM-DD>.md`.

2. **Decide which of two things the user wants.** Something to log ("log that I...", "add to today's note: ...", a description of something that happened) is a **log**. Anything else ("good morning", "what's on today", "what's due", a bare `/daily`) is a **brief**. If a message has both, do both: the brief first, then the log.

### Brief: what is waiting (writes nothing)

3. **Gather, in one pass:**
   - Inbox count: markdown files in `<inbox>`, not counting its `CLAUDE.md` guide file.
   - Due soon: notes in `<tasks>` with an open `- [ ]` box and a `due:` date from today to 3 days ahead.
   - Overdue: notes in `<tasks>` with an open `- [ ]` box and a `due:` date before today. Give the total and name at most five, the longest overdue first.
   - No date: notes in `<tasks>` with an open `- [ ]` box and no `due:` date (missing or empty). Give the total and name at most five, the most recently created first (by `created:`). Never name more than five: the total tells the user the rest exist.
   - Recent work: `git -C <vault> log --since="3 days ago" --oneline --no-merges | head -10`, summarized in a line or two.
   - Today's note, if it exists: how many entries it has.
   - **Open boxes left in old daily notes.** Earlier versions of this skill kept a task list inside each daily note. Look at the most recent daily note before today: if it has open `- [ ]` lines, count them and name at most five. Do not copy them anywhere.

4. **Brief the user,** short, and create no file:
   ```
   Inbox: N items
   Due soon: ...
   Overdue: N (up to five names)
   Tasks with no date: N (up to five names)
   Recent activity: ...
   ```
   Leave out any line whose count is zero. If old daily notes hold open boxes, add one line naming them and offer to turn each into a task note in `<tasks>`; do that only if the user says yes. End by asking if there is anything to log.

### Log: add an entry to today's note

5. **Open or create today's note.** If it exists, read it. If not, create it from `<templates>/daily.md`, filling `{{date}}` and `{{day}}`. If there is no template, use:
   ```markdown
   ---
   created: {{date}}
   tags: [daily]
   status: seed
   ---

   ## Log
   ```
   An older template with more sections (Focus, Tasks, Notes) still works: write under its Log section and leave the other sections empty. Never add sections.

6. **Write the entry** at the end of the Log section: a bold one-line summary, then the facts someone would need later, in the user's own words and numbers (what happened, the cause, what was done, the cost, where something lives). Name things plainly (the device, the shop, the person, the error message) so a search finds the entry. Wikilink a note only after checking that it exists.

7. **Route what doesn't belong here.** If the entry is about a project that has a note, write it in that project's log instead and say so. If it includes a to-do, offer to make it a task note in `<tasks>`; don't leave it only as a box in the daily note.

8. **Report** the path and the entry in one or two lines.

## Rules

- A brief never creates or changes a file.
- Never invent an entry, a task or a fact. Log only what the user said.
- Never edit an earlier day's note to change what happened. A correction goes in today's note.
- Keep the brief short: the user is orienting, not reading a report.
