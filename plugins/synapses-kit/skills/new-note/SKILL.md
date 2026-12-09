---
name: new-note
description: >-
  Use when the user wants a new vault note made from scratch ("make a note", "write up a note on X", "jot this down") or pasted content turned into a structured note. Not a URL to clip, a video to transcribe, or inbox triage.
---

## Step 0: load this vault's context

Run this first and keep its output in mind for every step below:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/kit.py" context new-note
```

It prints the vault root, the settings, the folder for each location (`inbox`, `seeds`, `concepts`, `people`, ...), and the vault owner's addendum for this skill if there is one. The addendum is the owner's own rules: follow it, and where it conflicts with this file, it wins. Use the printed folders, never guessed ones.

## Workflow

1. **Assess the input.** A topic or question: write original content. Pasted content or a file: structure and distill it. Several distinct topics: one note per topic plus an overview note linking them.

2. **Filename.** Kebab-case, descriptive, 2-5 words: `home-network-layout.md`, not `idea-1.md`.

3. **Tags.** Search the vault's frontmatter `tags:` lines and reuse existing tags. Pick 3-5. Create a new tag only when nothing existing fits and it will clearly apply to 2+ notes. Broad beats specific: `finance`, not `q3-bond-ladder`.

4. **Related notes.** Search the vault for the note's cluster: the project it belongs to, other notes on the same subject, the people involved, the concept pages it informs, the sources it came from. Link every one you find in a See Also section, each checked to exist; in a vault with some history that is usually three or more. A link has to be about the note's subject. Never link a note to make up the number, and never link an example note, a template, a guide file or the conventions page to show the note's shape. If nothing related exists yet, leave See Also out and say so in step 7: in a new vault that is the right answer. List good notes that don't exist under "Notes to create".

5. **Placement**, using the folders from step 0:
   - Project idea with no active work: `seeds`
   - Active project: `projects/<slug>/`
   - Task: `tasks`
   - Person: `people`
   - Verbatim source (transcript, article text): `sources`
   - The vault's settled view on a topic: `concepts`. If a page for the topic exists, extend it instead of creating a second one.
   - Anything else: `inbox`

6. **Write the note.** Start from the frontmatter block step 0 printed: keep every key in it and fill each `<...>`. Its `status` line gives the value for a person, a task and any other note. Add `source: <URL or origin>` only when the content came from outside. A key you have no value for (`due` on a task with no date) is left out, never written empty and never guessed. Then the body. If `templates` has a template for this kind (a person, a task), use its sections and put each fact the user gave under the one it belongs to, once. Otherwise:
   ```

   ## First section

   Substance first. H2 headings, short and scannable.

   ## See Also

   - [[related-note]]: why it is related
   ```

7. **Present for review:** filename, folder, tags, the links you found, and any "Notes to create".

## Rules

- Create only the new note. Don't edit other notes to add backlinks unless the user asks; the new note's See Also carries the links. The one exception is step 5: extending an existing concept page instead of starting a second one.
- Use only facts the user gave or the vault holds. Don't add questions, next steps or advice of your own: the note says what the user said, organised. Only when something the user asked you to write down depends on a fact you would have to guess (a person's skills, a date, a tool) does that one gap go under an "Open questions" heading instead of into the note as fact. A note with no such gap has no such heading.
- No single-use tags, and no more than 5 tags.
- No H1 in the body: the filename is the title.
- No padding or "this note covers..." preamble.
- Split, don't cram: a long note on 3 topics becomes 3 notes and an index.
