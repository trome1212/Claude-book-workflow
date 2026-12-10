---
name: book-draft
description: Draft, continuity-check, review and revise specific chapters of the active book. One full chapter cycle per chapter number.
argument-hint: "<chapter | range like 3-5 | next>"
disable-model-invocation: true
---

Chapters to process: "$ARGUMENTS" (if that is empty: next)

For each chapter N (for `next`, run `python3 scripts/book.py next` to find it), run the **chapter cycle** defined in CLAUDE.md, one chapter at a time, in order.

After each chapter, show one line: chapter, words, final score, passes. At the end, run `python3 scripts/book.py status`.
