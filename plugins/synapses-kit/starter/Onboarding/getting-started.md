---
created: {{setup_date}}
tags: [conventions, method]
status: evergreen
domain: both
---

The first week with this vault. Each step is one command typed to Claude Code from inside the vault folder.

## Day one

1. **`/daily`** tells you what is waiting: the inbox, what is due, what is overdue. To keep a record of something that happened (a repair, a purchase, a call), say "log that ..." and it goes in today's note.
2. **`/new-note`** followed by a thought writes it up, tags it, links it and files it. If it has no clear home it goes to `Inbox/`, which is fine.
3. **`/push`** commits what changed and pushes it. Nothing is saved to git until you run it.

## During the week

- **`/process-inbox`** files what has piled up in `Inbox/`.
- **`/ingest`** takes a page, a transcript or pasted text, saves it, and updates the concept pages it bears on.
- **`/brief`** followed by a person or a project tells you where you stand before a call. It reads; it never writes.
- **`/document`** at the end of a working session asks whether anything from the conversation should be kept. Usually the answer is no.

## Once a week

- **`/reflect`** reviews projects: which have no next step, which have gone quiet, which notes sit in the wrong place. It proposes; you decide.
- **`/lint`** reports stale claims, contradictions, dead links and orphaned notes. It only reports.

## When a project ends

- **`/close-project`** folds its working files into archive notes and updates the project note.

## Make it yours

- [[example-project]] and [[example-seed]] are examples. Once real ones exist they can move to `Projects/_archive/`, like anything else that is finished.
- Rename folders in `vault-layout.yaml`. Change required frontmatter in `vault-settings.yaml`.
- Put your own rules for a skill in `.claude/kit-addenda/<skill>.md`. They win over the skill.
- Run **`/synapses-kit:setup`** again any time. It adds what is missing, lists what you have changed, and never overwrites.

If two plugins offer a skill with the same name, type the full name: `/synapses-kit:reflect`.

## See Also

- [[vault-conventions]]: the rules
- [[capture-then-file]]: the habit underneath
