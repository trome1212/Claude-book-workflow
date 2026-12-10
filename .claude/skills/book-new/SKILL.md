---
name: book-new
description: Start a new book project. Interviews the author about the premise, then scaffolds books/<slug>/. Use when the user wants to begin a new book.
argument-hint: "[working title or idea]"
disable-model-invocation: true
---

Start a new book. The user's opening idea: $ARGUMENTS

1. Interview the author briefly, in one message with at most 6 questions, about whatever the idea above doesn't already answer:
   - title (a working title is fine), genre, audience
   - target length: default 90,000 words in 30 chapters; adjust by genre (cozy mystery ~70k, epic fantasy ~120k, novella ~30k)
   - the core idea, must-haves and things to avoid
   - autonomy: `checkpoints` (pause for approval after the bible, the outline and each act) or `auto` (run to the end)
   Tell them any answer can be "you decide".
2. Create the project:
   `python3 scripts/book.py new <slug> --title "<title>" --genre "<genre>" --words <n> --chapters <n> --autonomy <mode> [--author "<name>"]`
3. Fill in `books/<slug>/premise.md` from their answers, in their words where possible. Mark the gaps "(worldbuilder decides)".
4. Show them the premise and suggest the next step: `/book-bible`, or `/book-run` to go end to end.
