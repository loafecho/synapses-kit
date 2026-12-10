---
name: daily
description: >-
  Use when the user wants to start their day or see what is waiting ("good morning", "what's on today", "what's due"), to log something that happened to today's note ("log this", "add this to today's note"), or to look back at a day ("what did I do yesterday"). Notes on other topics use new-note.
---

## Step 0: load this vault's context

Run this first and keep its output in mind for every step below:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/kit.py" context daily
```

It prints the vault root, the folder for each location (`daily`, `inbox`, `tasks`, `templates`), and the vault owner's addendum for this skill if there is one. The addendum is the owner's own rules: follow it, and where it conflicts with this file, it wins. Use the printed folders, never guessed ones.

## What the daily note is

A log, not a form. Today's note holds short entries about things that happened and have no better home: a repair, a purchase, an account detail, an incident, a lesson learned. It is created when the first entry is written. A day with nothing logged has no note, and that is normal.

Work on a project goes in that project's log. A to-do goes in `<tasks>` as its own note, never in a daily note. The daily note is how those loose things stay findable later by searching the vault.

## Workflow

1. **Today's date.** `date +%Y-%m-%d` and `date +%A`. Today's note is `<daily>/<YYYY-MM-DD>.md`.

2. **Decide what the user wants.**
   - Something that happened, to be kept ("log that I...", "add to today's note: ...") is a **log**.
   - A question about a past day ("what did I do yesterday", "what did I log on the 3rd") is a **look back**.
   - Anything else ("good morning", "what's on today", "what's due", a bare `/daily`) is a **brief**.
   - A message with more than one: do each, the brief first.

### Brief: what is waiting

3. **Gather, in one pass.** "Open" below means a task note whose `status:` is missing or is not `done`, `cancelled` or `archived`, and that has at least one `- [ ]` or no checklist at all (a note whose boxes are all ticked is not open).
   - Inbox count: markdown files in `<inbox>`, not counting its `CLAUDE.md` guide file.
   - Due soon: open notes in `<tasks>` with a `due:` date from today to 3 days ahead. Give the total and name at most five, the soonest first.
   - Overdue: open notes in `<tasks>` with a `due:` date before today. Give the total and name at most five, the longest overdue first.
   - No date: open notes in `<tasks>` with no `due:` date (missing or empty). Give the total and name at most five, the most recently created first (by `created:`).
   - Never name more than five per line, and don't name the rest anywhere else in the reply: the total tells the user they exist, and they can ask for the full list.
   - Recent work: `git -C <vault> log --since="3 days ago" --oneline --no-merges | head -10`, summarized in a line or two. If the vault has no git history yet, leave this line out.
   - Today: the number of entries (bold summary lines) under `## Log` in today's note, if it exists.
   - **Open boxes left from older versions.** Earlier versions of this skill kept a task list inside each daily note and copied it forward every day. Find the newest daily note before today that has an open `- [ ]` line, however old it is. Look at it and the daily notes of the 30 days before it, and collect each distinct open-box text (`- [ ]`, compared ignoring case). Keep a text only if no later daily note has the same text ticked (`- [x]`), and no note in `<tasks>` already has it as a checklist line (it was moved before). Do not copy them anywhere.
   - **An old daily template or guide.** If `<templates>/daily.md` has `## Focus`, `## Tasks` or `## Notes` sections, or `<daily>/CLAUDE.md` says open boxes are carried over, the vault still has the text of an older version.

4. **Brief the user,** short. The brief itself creates and changes no file; the two offers below write only after the user says yes.
   ```
   Inbox: N items
   Due soon: N (up to five names)
   Overdue: N (up to five names)
   Tasks with no date: N (up to five names)
   Recent activity: ...
   Today: N entries logged
   ```
   Leave out any line whose count is zero. Then, only when they apply:
   - Old open boxes: "N open boxes are still in old daily notes: <up to five>." Offer to make a task note in `<tasks>` for every one of the N (in the vault's task format: one note per to-do, the box text as its checklist line). Do it only if the user says yes, then say how many were made. Leave the old notes as they are.
   - Old template or guide: one line saying the vault's daily template or guide still has text from an older version, and offer to update it. If the user says yes, change only the old parts and keep everything else the user wrote: in the template, remove the `## Focus`, `## Tasks` and `## Notes` headings only if nothing is written under them, and make sure a `## Log` section exists; in the guide, replace only the old sentences (the one about carrying open boxes over, and any that send loose thoughts or tasks to a Notes, Tasks or Focus section) with "The daily note is a log of things that happened; to-dos go in" followed by the tasks folder's real name (for example `Tasks/`). Never rewrite either file wholesale. Say what changed.
   End by asking if there is anything to log.

### Look back: what happened on a day (writes nothing)

5. Read that day's note in `<daily>` and summarize its Log entries (and any other filled-in sections) in a few lines. If there is no note for that day, say so, and mention the vault's commits from that day if there are any: `git -C <vault> log --since="YYYY-MM-DD 00:00" --until="YYYY-MM-DD 23:59" --oneline --no-merges` with that day's date. Never create or change a file.

### Log: add an entry to today's note

6. **Route first.** If the entry is about a project that has a note, write it in that project's log instead, say so, and do not create today's note. If the message includes a to-do, keep only what happened in the entry and offer to make the to-do a task note in `<tasks>`; never write it as a `- [ ]` box in the daily note. If the message is only a to-do, create no daily note: just offer the task note.

7. **Open or create today's note.** If it exists, read it. If not, create it from `<templates>/daily.md`, filling `{{date}}` and `{{day}}`. If there is no template, use:
   ```markdown
   ---
   created: {{date}}
   tags: [daily]
   status: seed
   ---

   ## Log
   ```
   An older template with more sections (Focus, Tasks, Notes): create today's note without those headings when they are empty in the template, keeping everything else it has, and write under `## Log`. This shapes today's note only; the template file itself changes only through the brief's offer. If the template has no `## Log` section, add one at the end. Add no other sections.

8. **Write the entry** at the end of the Log section: a bold one-line summary, then the facts someone would need later, in the user's own words and numbers (what happened, the cause, what was done, the cost, where something lives). Name things plainly (the device, the shop, the person, the error message) so a search finds the entry. Wikilink a note only after checking that it exists.

9. **Report** the path and the entry in one or two lines.

## Rules

- A brief and a look back write nothing on their own. Files change only when the user says yes to one of the brief's offers.
- Never invent an entry, a task or a fact. Log only what the user said.
- Never edit an earlier day's note to change what happened. A correction goes in today's note.
- Never commit or push. Saving to git is `/push`'s job.
- Keep the brief short: the user is orienting, not reading a report.
