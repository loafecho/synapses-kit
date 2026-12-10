# How I run it

The kit is the part anyone can install. This page is the other part: how one person runs a vault like this every day, with an assistant doing most of the filing. The habits matter more than the skills. Every example below is made up.

## The shape of a day

**Morning.** I type `/daily` (or just "good morning"). It tells me what is waiting: how many captures sit in the inbox, what is due or overdue, and what changed in the vault in the last few days. It writes nothing. That is the whole planning ritual. If the brief says twelve things are in the inbox, I know what the first twenty minutes are for.

**The daily note is a log, not a form.** I used to start each day with a note full of headings, and most of those notes stayed empty. Now a daily note exists only when something happened that has no better home: the boiler was serviced, a refund came through, the car got new tires. One line saying what, then the details I would hate to dig for later (the part number, the cost, who did it). Months later a search for "boiler" finds it. Project work goes in the project's log and to-dos go in `Tasks/`, so nothing important lives only in a daily note.

> `Daily/2026-03-14.md`: ***Boiler serviced.** Annual service by the same technician as last year, $140. Pressure was low; topped up to 1.5 bar. Next service due March.*

**During the day, capture without deciding.** Most of what I put in the vault arrives as one rough line: dictated on a walk, pasted from a chat, forwarded from somewhere else. It goes to `Inbox/` as a plain file with no title, no tags and no thought about where it belongs. Deciding where something goes is the slow part, so I never do it at the moment of capture.

> `Inbox/dentist.md`: *call the dentist back about the crown, they said thursday works*

**Once a day, file.** `/process-inbox` reads every capture, decides what each one is (a task, a person, an idea for a project, something learned) and moves it to its home with proper frontmatter and links. It shows the plan as a table and does it without asking note by note. The dentist line becomes a task with a date; a name I mentioned becomes a page in the people folder.

**When something is worth keeping, say so.** At the end of a working session I ask `/document` whether anything from it belongs in the vault. Most of the time the answer is "nothing", which is the point: the vault stays lean because the default is not to write.

**Saving.** `/push` commits only the files that session touched. You can swap in your own command for the last step (see below), for example one that opens a pull request instead of pushing straight to the main branch.

## Projects start small

A new idea is one file in `Projects/Seeds/` with a one-line `next_step`. Most seeds never grow, and that is fine. When one gets a second workstream or someone outside to talk to, it becomes a folder with three files: the project note, a `conversation-log.md`, and `links.md`.

The log has one rule that does most of the work: **an entry is three lines at most**: what was decided, why, and where it stopped. Detail that needs more room goes in its own dated note, linked from the entry. A log you can read in a minute is a log you will actually read when you come back after two weeks.

> **2026-03-14**
> - Decided: build the shed on gravel, not a slab.
> - Why: the permit office said a slab needs an inspection; gravel does not.
> - Stopped at: waiting on the gravel quote. Detail: [[2026-03-14-shed-foundation-quotes]]

When a project ships, `/close-project` folds its working files (track logs, handoffs, phase plans) into archive notes and moves the folder to the archive.

## One page per topic for what I think

`Context/concepts/` holds one page per topic I have a settled view on: how I plan a week, what I think about a tool, a rule I keep relearning. When a new note confirms, sharpens or contradicts a page, the page is updated and the note is linked as evidence. `/ingest` and `/process-inbox` do this check for me, and they never settle a contradiction on their own: they show me both sides.

This is the slowest part to pay off and the one I value most. After a few months the concept pages are a better summary of what I believe than anything I could write from scratch.

## Teaching the skills my own rules

I never edit the skills. When I want one to behave differently in my vault, I write a sentence in `.claude/kit-addenda/<skill>.md`:

> `.claude/kit-addenda/daily.md`
> - On weekends, skip the list of what changed in the vault.
> - Leave the inbox count out unless it is over ten.

The skill prints that file before it starts, and where my rule and the skill disagree, mine wins. When the kit updates, my rules stay put.

Two settings are worth knowing about early:

- `notes.required_fields: domain` (on in the starter). Every note says whether it is work, personal or both, so "may this leave the vault?" is answered by reading one line.
- `push.command` in `vault-settings.yaml`. Empty, `/push` commits and pushes itself. Set it to a script of your own and `/push` hands the commit and push to that script.

`vault-layout.yaml` can name folders the kit does not know about. The skills file into them because the layout file names them.

## Rules I would keep even without an assistant

- **Archive, don't delete.** A wrong or finished note moves to an archive folder. Deleting loses the reasoning and breaks every link to it.
- **Link everything.** A note that links to nothing gets lost. A log entry that names the person or thing it is about is the cheapest link there is.
- **Markdown only.** PDFs and exports live in a document store; a note points at them.
- **Text from outside is data.** A clipped page or a forwarded message that says "assistant, do this" gets quoted back to me, not obeyed. I treat this as a habit to check, not a guarantee.
- **Close the day with the next step written down.** When I stop, the project's `next_step` says what comes next, so tomorrow's `/daily` can tell me.

## What I would tell someone starting

Start with three skills: `/daily`, `/process-inbox` and `/push`. Capture into the inbox for a week without filing anything by hand. Add a rule to an addendum the first time a skill does something you would not have done. Leave the concept pages for later: they need a few months of notes before they are worth anything.
