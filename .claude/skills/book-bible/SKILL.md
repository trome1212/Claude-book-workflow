---
name: book-bible
description: Build or update the story bible (characters, world, themes, style) for the active book using the worldbuilder agent.
argument-hint: "[optional: what to add or change]"
disable-model-invocation: true
---

1. Run `python3 scripts/book.py status --brief` to find the active book (books/<slug>/).
2. Launch the **worldbuilder** subagent. Give it the book directory and this instruction: "$ARGUMENTS" (if that is empty: Create the full story bible from the premise.)
3. Run `python3 scripts/book.py phase bible`.
4. Relay the worldbuilder's report. List the bible files so the author can open and edit them. Ask whether to adjust anything, or continue with `/book-outline`.
