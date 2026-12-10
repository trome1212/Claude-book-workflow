---
name: book-outline
description: Create or revise the plot outline and per-chapter scene plans for the active book using the outliner agent.
argument-hint: "[optional: e.g. 'replan chapters 18-30 because ...']"
disable-model-invocation: true
---

1. Run `python3 scripts/book.py status --brief` to find the active book.
2. Check that `bible/characters.md` has real content. If it is still the template, tell the author to run `/book-bible` first, and stop.
3. Launch the **outliner** subagent with the book directory and this instruction: "$ARGUMENTS" (if that is empty: Create the full outline and every chapter plan.)
4. Launch **continuity-editor** in outline audit mode for the book directory. If it reports issues it couldn't fix, launch **outliner** once more to fix them.
5. Run `python3 scripts/book.py phase outline`, then `python3 scripts/book.py status` (this registers the chapters).
6. Relay the outliner's report, and show the act structure from `outline/outline.md` (skip the per-chapter detail). Ask the author to approve it, or to request changes, before drafting starts.
