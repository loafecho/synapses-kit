This folder is a notes vault: plain markdown files, linked to each other, kept in git. The rules are in [[vault-conventions]]. Each folder has its own `CLAUDE.md` saying what belongs there: read it before working in that folder, and update it in the same pass when what the folder holds changes.

## Where things go

| Folder | Holds |
|---|---|
| `Inbox/` | Anything new that has no home yet. `/process-inbox` files it. |
| `Daily/` | One note per day, `YYYY-MM-DD.md`. |
| `Tasks/` | Checklists and anything with a due date. |
| `Projects/` | Ideas in `Seeds/`, active work in `Projects/<slug>/`, finished work in `_archive/`. |
| `Context/` | What you know and think. Settled views live in `concepts/`. |
| `People/` | One note per person you deal with: colleagues, clients, friends, the plumber. |
| `Resources/` | `templates/` for new notes, `sources/` for text you saved word for word. |
| `Onboarding/` | How this vault works: [[vault-conventions]] and [[getting-started]]. |

## Three rules that hold everywhere

- **Link with `[[wikilinks]]`.** A note that links to nothing gets lost.
- **Markdown only.** PDFs, images and exports live somewhere else; a note can point at them.
- **Archive, don't delete.** A note that is finished or wrong moves to an archive folder. The one exception is `/close-project`, which copies a finished project's working files into an archive note and then removes the originals.

## Settings

`vault-settings.yaml` and `vault-layout.yaml` at the top of the vault tell the skills how this vault is set up. Your own rules for a skill go in `.claude/kit-addenda/<skill>.md`.
