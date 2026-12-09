---
name: daily
description: >-
  Use when the user wants to open or create today's daily note, start their day, or log an entry to today ("good morning", "add this to today's note", "what did I work on yesterday"). Notes on other topics use new-note.
---

## Step 0: load this vault's context

Run this first and keep its output in mind for every step below:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/kit.py" context daily
```

It prints the vault root, the folder for each location (`daily`, `inbox`, `tasks`, `templates`), and the vault owner's addendum for this skill if there is one. The addendum is the owner's own rules: follow it, and where it conflicts with this file, it wins. Use the printed folders, never guessed ones.

## Workflow

1. **Today's date.** `date +%Y-%m-%d` and `date +%A`. Today's note is `<daily>/<YYYY-MM-DD>.md`.

2. **If today's note exists:** read it. Summarize the open `- [ ]` tasks and which sections have content, then ask what to add. To log something, append it under the section the user names, or the note's log or notes section by default, and say where it went. Stop here.

3. **If it does not exist, create it:**

   a. **Template.** Read `<templates>/daily.md`. If there is none, use:
      ```markdown
      ---
      created: {{date}}
      tags: [daily]
      status: seed
      ---

      ## Focus

      ## Tasks

      ## Notes

      ## Log
      ```

   b. **Carry forward.** Find the most recent daily note before today, looking back up to 3 days. Copy every open `- [ ]` line from it into today's Tasks section. Never copy `- [x]` lines. If the last note is more than 3 days old, say how old it is and carry from it anyway; if there is none, start empty.

   c. **Context,** gathered in one pass:
      - Inbox count: markdown files in `<inbox>`.
      - Due soon: notes in `<tasks>` with a `due:` date from today to 3 days ahead.
      - Overdue: notes in `<tasks>` that have an open `- [ ]` box and a `due:` date before today. Give the total and name at most five, the longest overdue first.
      - No date: notes in `<tasks>` that have an open `- [ ]` box and no `due:` date (missing or empty). Give the total and name at most five, the most recently created first (by `created:`). Never name more than five: the total tells the user the rest exist.
      - Recent work: `git -C <vault> log --since="3 days ago" --oneline --no-merges | head -10`, summarized in a line or two.

   d. **Write the note.** Fill the template's `{{date}}` and `{{day}}` placeholders and put the carried tasks under Tasks. Keep the template's sections exactly: add none, drop none. Never invent a task or a note.

   e. **Brief the user:**
      ```
      Daily note created: <path>
      Carried forward: N tasks
      Inbox: N items
      Upcoming due: ...
      Overdue: N (up to five names)
      Tasks with no date: N (up to five names)
      Recent activity: ...
      What's on your mind today?
      ```

## Rules

- Only carry explicit open checklist items. Nothing is invented.
- Use the template as it is.
- If a carried task names a project that has a note, wikilink it, after checking the note exists.
- Keep the brief short: the user is orienting, not reading a report.
