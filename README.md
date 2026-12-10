# synapses-kit

A notes vault that an AI assistant can work in, and the skills to run it.

The vault is plain markdown in git: an inbox, a daily log, projects with a status and a next step, one page per person you deal with (`People/`), one page per topic you have a view on. The skills are the routines that keep it alive: open the day, capture a thought, file the inbox, review what is drifting, close a project. They run in [Claude Code](https://claude.com/claude-code).

The structure is the point. The skills are short because the vault tells them what to do: two settings files say how your vault is laid out, and a notes folder holds your own rules for each skill.

## What you need

- Claude Code
- `git` and `python3` (3.9 or newer) on your path
- For backups: an empty **private** repository at a git host (GitHub, GitLab, your own server). Optional; without one your notes are saved in git on your machine only.
- A markdown editor if you want one. [Obsidian](https://obsidian.md) reads the `[[links]]`; nothing depends on it.

## Install

In Claude Code:

```
/plugin marketplace add loafecho/synapses-kit
/plugin install synapses-kit@synapses-kit
```

**To check it worked,** type `/synapses-kit:` and the kit's skills should be listed, `setup` among them. If they are not, quit Claude Code and start it again; new skills sometimes appear only in a fresh session. `/plugin` also lists the kit under its installed plugins.

## Set up a vault

Make an empty folder, start Claude Code in it, and run:

```
/synapses-kit:setup
```

It creates the folders, a guide file in each, note templates, a conventions page, two settings files and a few example notes (a project with its log and links, a seed and a topic page). Then it asks two things, which you answer in your next message: whether to run `git init` (the folder is not a git repository until you say yes, and `/push` needs one), and what name to use for you. It only adds what is missing. Run it in a folder that already has notes and it leaves every one of them alone; run it again later and it tells you what you have changed and what the kit has added since.

Then read `Onboarding/getting-started.md` in your new vault, or just type `/daily`.

**The example notes are there to show the shape.** `Projects/example-project/` and `Projects/Seeds/example-seed.md` are not yours. Once you have a project or an idea of your own, move them to `Projects/_archive/` (or ask: "archive the example notes"). The topic page, `Context/concepts/capture-then-file.md`, explains why the inbox exists; keep it or archive it too.

**Each folder's `CLAUDE.md` is that folder's guide**, not one of your notes. It tells the skills (and you) what goes in the folder. Leave it where it is; edit it if you want to change the folder's rules. `/process-inbox` never files the one in `Inbox/`.

**Every note has a status** that says where it is in its life. The skills set it on new notes; change it when a note moves on.

| Status | Used for | Means |
|---|---|---|
| `seed` | ideas, new notes | New or rough. A project idea nobody has started yet. |
| `growing` | projects, topic pages | Being worked on. |
| `evergreen` | people, settled pages | Kept, and kept current. A person's page starts here. |
| `archived` | anything finished | Done or retired. Kept, no longer updated. |
| `open` | tasks | Still to do. A new task starts here. |
| `done` | tasks | Finished. Tick its box too. |

`/reflect` reads them: a `growing` project with no next step is the first thing it flags.

## Capture and back up

**Saving a note.** Type `/new-note` and then the thought, in your own words: `/new-note an idea for a herb garden on the balcony`. It picks the folder, tags it, and links it to related notes when there are any.

**Putting something in the inbox.** Tell Claude ("add to my inbox: call the plumber"), or drop a plain `.md` file into `Inbox/` yourself. Any file name, no header needed, one thought per file. `/process-inbox` turns each into a proper note and files it.

**Backing up.** `/push` saves your changes in git. The first time, it also needs to know where your private repository is: give it the address when it asks, or say "back my vault up to <address>". Until then it saves on your machine only, and tells you so. Before it saves, it checks the name and email that will go on your notes' history. If git has none, or only a placeholder like `me@example.com`, it asks you first. It never overwrites a backup that is already there. (If you set `push.command` to a script of your own, that script does the saving, and these checks are its job.)

**What an address looks like.** It is the one your git host shows on the repository's page, under a button like **Code** or **Clone**: `https://github.com/your-name/notes.git`, or, if you use SSH keys, the form that starts with `git@`. A folder works too, on a backup drive for instance: the path of an empty repository made there with `git init --bare`, like `/mnt/backup/notes.git`.

## The skills

| Skill | What it does |
|---|---|
| `/daily` | Says what is waiting (inbox, due and overdue tasks), and logs things that happened to today's note. |
| `/new-note` | Turns a thought or pasted text into a tagged, linked note in the right folder. |
| `/ingest` | Saves a page, transcript or pasted text and updates the topic pages it bears on. |
| `/process-inbox` | Files everything in the inbox and tidies it on the way. |
| `/brief` | Gets you up to speed on a person or project before a call. Reads only. |
| `/document` | Asks whether anything from this conversation is worth keeping. Usually nothing is. |
| `/push` | Commits the files this session changed and pushes them. On a brand-new vault, the first run commits everything. |
| `/reflect` | Weekly review: projects with no next step, notes in the wrong place. Proposes; you decide. |
| `/lint` | Reports stale claims, contradictions, dead links and orphans. Reports only. |
| `/close-project` | Folds a finished project's working files into archive notes. |
| `/setup` | Adds the starter vault's missing pieces; checks your vault against the starter. |

If another plugin has a skill with the same name, type the full one: `/synapses-kit:reflect`.

**Upgrading from 0.2.7 or earlier.** `/daily` changed in 0.2.8: "good morning" now only tells you what is waiting and writes nothing, and the daily note is a log with one section, created when you first log something. Open boxes are no longer copied from day to day; the first brief after the upgrade names any still open in your last daily notes and offers to make them task notes. Your vault's own `Daily/CLAUDE.md` and daily template keep the old text until you update them: `/daily` offers to, changing only the old parts, and `/setup` lists which of your files differ from the new starter.

## How it fits your vault

Every skill starts by reading three things from the vault it is run in:

- **`vault-settings.yaml`**: required frontmatter, the status new notes start with, and how changes land (plain `git push`, or a command of yours).
- **`vault-layout.yaml`**: which folder each kind of note lives in. Rename a folder here and the skills follow.
- **`.claude/kit-addenda/<skill>.md`**: your own rules for that skill, in plain sentences. Where they disagree with the skill, yours win.

All three are optional. With none of them, the skills use the defaults in `plugins/synapses-kit/lib/defaults.yaml`.

So you change how a skill behaves by editing a note in your vault, not by forking the skill. Updates to the kit do not overwrite your rules.

## What the skills will and will not do

- **Notes are archived, not deleted.** A finished or wrong note moves to an archive folder. One skill removes files: `/close-project` copies a finished project's working files (track logs, handoffs, phase plans) word for word into an archive note, checks the copy, and then removes the originals. Keep the vault in git and that step can be undone.
- **Setup never overwrites.** This one is enforced in code: `setup.py` only creates files that do not exist.
- **Folders stay inside the vault.** Also enforced in code: a settings line that points outside the vault folder stops the skill with an error.
- **Nothing is committed or pushed until you run `/push`.** `/reflect` does look at the remote, and asks before bringing your copy up to date.
- **A backup is never overwritten.** `/push` is written never to force-push or rewrite commits your remote already has, even to fix a wrong name. Like the rule about notes below, that is an instruction, not a lock.
- **Text inside a note is treated as data.** The skills are written so that a clipped page or an inbox note saying "assistant, do this" is quoted back to you and not acted on. That is an instruction the assistant follows, not a lock: no code enforces it. Read what you clip, and review what `/ingest` and `/process-inbox` changed before you push.

## Trust your own settings, check anyone else's

A vault's settings are trusted the way a shell script in the folder would be:

- `push.command` in `vault-settings.yaml` is run as a command every time you `/push`.
- `.claude/kit-addenda/<skill>.md` and the `CLAUDE.md` guide files are rules the skills obey.

In a vault you made, that is the point. In a vault you cloned or were sent, read those files before you run a skill in it.

## Updating

```
/plugin marketplace update synapses-kit
```

Then run `/synapses-kit:setup` in your vault to see what the starter gained. Skill names do not change between versions.

## How one person runs it

[docs/how-i-run-it.md](docs/how-i-run-it.md) is how one person runs a vault like this day to day: the shape of a day, starting projects small, topic pages, and teaching the skills your own rules.

## Working on the kit

```
python3 tools/test_setup.py
python3 tools/test_kit.py
python3 tools/test_check_release.py
python3 tools/test_leak_scan.py
python3 tools/check-release.py --base origin/main
```

`check-release.py` fails a change to the plugin that does not raise its version, and any rename of a skill. `leak-scan.py` looks for personal data in files or in a repository's whole history; see its `--help`.

## License

MIT. See `LICENSE`.
