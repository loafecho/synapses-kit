Your own rules for each skill live in this folder, one file per skill, named after it: `daily.md`, `push.md`, `process-inbox.md` and so on.

Every skill reads its file before it does anything. Where your rule and the skill disagree, your rule wins. Write rules as plain instructions:

```markdown
- Carry over at most five open tasks; list the rest under "Parked".
- Never file a note into Context/ without asking me first.
```

A skill with no file here runs on its defaults. `/reflect` keeps its run history in `reflect-log.md` in this folder.
