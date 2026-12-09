Everything you are building or might build.

| Where | What |
|---|---|
| `Seeds/<slug>.md` | An idea with no work started. One file, no folder. |
| `<slug>/` | An active project. Created when the work starts. |
| `_archive/` | Finished or retired projects and seeds. Moved here, never deleted. |

An active project's folder holds three files and stays flat (no subfolders):

- `<slug>.md`: what it is and where it stands. Frontmatter carries `status` and `next_step`.
- `conversation-log.md`: dated entries, newest first, three lines each: what was decided, why, where it stopped.
- `links.md`: repos, documents and pages that live outside the vault.

`next_step` is one line saying what happens next. A project without one is drifting, and `/reflect` will say so. [[example-project]] shows the shape. It is an example: once a real project exists, it can move to `_archive/`.
