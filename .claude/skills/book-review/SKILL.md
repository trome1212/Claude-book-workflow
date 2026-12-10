---
name: book-review
description: Re-run the critic (and optionally the reviser) on chapters of the active book, e.g. after the author has edited them by hand.
argument-hint: "<chapter | range> [--revise]"
disable-model-invocation: true
---

Arguments: $ARGUMENTS

For each chapter N in the range:
1. Launch **continuity-editor** for chapter N, because the author may have changed facts.
2. Launch **critic** for chapter N, passing the continuity report. Record the score with `python3 scripts/book.py set N reviewed --score X`.
3. If `--revise` was given and the score is below the pass threshold, continue the revision loop from the chapter cycle in CLAUDE.md.

Finally, show a table of the chapters with their scores and top issues.
