# Book Harness

This repository is a long-form book-writing pipeline. Each book lives in `books/<slug>/`, and the active book's slug is in `books/.active`. `scripts/book.py` handles all bookkeeping. Never edit `state/progress.json` by hand; use the script.

## Commands
| Command | What it does |
|---|---|
| `/book-new [idea]` | Interview the author and scaffold a new book |
| `/book-bible [change]` | Build or update the story bible (worldbuilder) |
| `/book-outline [change]` | Plan the structure and per-chapter scene plans (outliner) |
| `/book-draft <N\|N-M\|next>` | Run the chapter cycle for specific chapters |
| `/book-run [auto\|until chapter N]` | Run the whole pipeline from wherever the book is; resumable |
| `/book-review <N\|N-M> [--revise]` | Re-review chapters, e.g. after hand edits |
| `/book-status` | Progress, scores, flagged chapters |
| `/book-export [epub docx pdf]` | Assemble the manuscript and export it |

## Book layout
```
books/<slug>/
  config.json           title, target words, chapters, autonomy, review threshold, max passes
  premise.md            the author's idea
  bible/                style.md, characters.md, world.md, themes.md
  outline/              outline.md (structure) + chNN.md (scene plans)
  drafts/chNN.md        chapter prose
  reviews/chNN.md       critic's latest review
  state/                progress.json, summaries.md, continuity.md, brief-chNN.md
  manuscript/           book.md, book.epub, book.docx
```

## Orchestration rules (for the main session)
- **You orchestrate; subagents write.** Never draft or revise prose yourself. Delegate to the agents in `.claude/agents/`.
- **Keep your context lean.** Don't read chapter drafts into the main session. Work from the agents' short reports and `book.py status`. Memory lives on disk: summaries.md and continuity.md, not your context.
- **Always pass the book directory** (e.g. `books/my-book`) and the chapter number to each agent.
- **Run one chapter at a time, in order.** Chapter N+1's brief depends on chapter N's summary and continuity state, so never draft chapters in parallel.
- **Respect the author's edits.** If a file in `bible/`, `outline/` or `drafts/` was edited by hand, treat it as canon.
- **Checkpoints.** When `config.json` has `"autonomy": "checkpoints"`, stop for approval after the bible, after the outline, and at the end of each act. When it is `"auto"`, continue without stopping, but still stop on repeated failures.

## The chapter cycle
For chapter N in book directory D, with `max = config.max_revision_passes` and `threshold = config.review_pass_score`:

1. `python3 scripts/book.py brief N` builds the bounded context pack at `D/state/brief-chNN.md`.
2. **chapter-drafter** (D, N) writes `drafts/chNN.md`. Then run `python3 scripts/book.py set N drafted`.
3. **continuity-editor** (D, N) updates summaries.md and continuity.md, and reports CLEAN or ISSUES.
4. **critic** (D, N, plus the continuity report) writes `reviews/chNN.md` and reports `SCORE: X`. Then run `python3 scripts/book.py set N reviewed --score X`.
5. If X < threshold and passes < max:
   - **reviser** (D, N, plus the continuity issues) edits the chapter. Run `python3 scripts/book.py set N revised`.
   - Go back to step 3: continuity, then the critic again.
6. A revised chapter is always re-reviewed, including after the last allowed pass, so its final score is recorded.
7. If the chapter still hasn't passed after `max` passes, `book.py status` flags it automatically. Leave it flagged and move on; the author decides later.

If an agent fails or returns nothing, retry once. If it fails a second time, stop and tell the author.
