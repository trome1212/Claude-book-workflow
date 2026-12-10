---
name: book-run
description: Run the full book pipeline for the active book, from wherever it currently is (bible -> outline -> every chapter cycle -> export), respecting the book's autonomy setting.
argument-hint: "[optional: 'until chapter N' | 'auto' to skip checkpoints this run]"
disable-model-invocation: true
---

Run the pipeline for the active book. Options: $ARGUMENTS

Follow the orchestration rules in CLAUDE.md. You are the orchestrator: delegate all creative work to the subagents, and keep your own context lean.

1. Run `python3 scripts/book.py status`, and read `config.json` for the autonomy setting. If the options say `auto`, run without checkpoints this time.
2. **Bible.** If the bible files are still templates, launch **worldbuilder**, then run `python3 scripts/book.py phase bible`. At a checkpoint, summarize the bible and stop for approval.
3. **Outline.** If `outline/` has no chapter files, launch **outliner**, then **continuity-editor** in outline audit mode (re-run **outliner** once if issues remain), then run `python3 scripts/book.py phase outline`, then `python3 scripts/book.py status`. At a checkpoint, show the act structure and stop for approval.
4. **Drafting.** Run `python3 scripts/book.py phase drafting`. Then loop: run `python3 scripts/book.py next`. While it names a chapter, run the **chapter cycle** from CLAUDE.md for that chapter.
   - After each chapter, print one progress line: `ch N | words | score | passes`.
   - At a checkpoint, when the chapter just finished ends an act or part in `outline/outline.md`, stop and give the author a short act report: summaries, scores, and any flagged chapters.
   - Stop early if the options gave a limit ("until chapter N").
   - Every 5 chapters, if a story change has made the remaining plans obsolete (continuity issues pointing at future chapters, or a reviser's deviation that affects later chapters), launch **outliner** to replan only the chapters not yet drafted.
5. **Finish.** When `next` says "polish / export", run `python3 scripts/book.py phase polishing`. List any flagged chapters, then run `python3 scripts/book.py export`. Run `python3 scripts/book.py phase done` only when no chapters are flagged.

If you are interrupted or run out of context, all state is on disk: running `/book-run` again resumes where it stopped.
