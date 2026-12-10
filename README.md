# Book Harness for Claude Code

A pipeline for writing long-form books inside Claude Code, built from slash commands, specialist subagents and on-disk state, so a 100k-word novel stays consistent and can be resumed at any point.

## Quick start
```bash
cd book-harness
claude
> /book-new a lighthouse keeper discovers the light is keeping something out
> /book-run
```
Run `/book-run` again after any interruption: it resumes from where it stopped.

## How it works
```
premise ─▶ worldbuilder ─▶ bible ─▶ outliner ─▶ outline + chapter plans
                                                     │
            ┌────────────── for each chapter ────────┘
            ▼
   book.py brief ─▶ chapter-drafter ─▶ continuity-editor ─▶ critic ──score ≥ 8──▶ next chapter
                                              ▲                │
                                              └── reviser ◀────┘ score < 8 (max 2 passes)
                                                                       │
                                                     all chapters ─▶ export (EPUB/DOCX/PDF)
```
- **Bounded context.** Each chapter is drafted from a brief: the style guide, the arc, chapter summaries, the current story state, the chapter plan and the tail of the previous chapter. It never needs the whole book.
- **Continuity memory.** After every chapter, `state/continuity.md` (who is where, who knows what, open threads, established facts) and `state/summaries.md` are updated.
- **Quality gate.** The critic scores 6 dimensions, and the chapter's score is the *lowest* of them. Below the threshold, the reviser applies the notes and the chapter is reviewed again. Chapters that never pass are flagged for you.
- **Checkpoints.** `autonomy: checkpoints` pauses after the bible, after the outline and after each act. `auto` runs straight through.

## Tuning (books/<slug>/config.json)
| Key | Default | Meaning |
|---|---|---|
| `target_words` / `chapters` | 90000 / 30 | Sets the per-chapter target |
| `autonomy` | checkpoints | `checkpoints` or `auto` |
| `review_pass_score` | 8 | Critic score needed to pass |
| `max_revision_passes` | 2 | Revision attempts before a chapter is flagged |
| `context_tail_words` | 1200 | Words of the previous chapter given to the drafter |

**Models:** every agent's frontmatter in `.claude/agents/*.md` says `model: inherit`. To lower cost, set `model: sonnet` on continuity-editor; put your strongest model on chapter-drafter and critic.

**Your edits are canon.** Edit any bible file, chapter plan or draft by hand. Then run `/book-review N` to bring continuity back in line.

## Files
- `.claude/agents/`: worldbuilder, outliner, chapter-drafter, continuity-editor, critic, reviser
- `.claude/skills/`: the `/book-*` commands
- `CLAUDE.md`: orchestration rules and the chapter cycle
- `scripts/book.py`: state, briefs, word counts, assembly, pandoc export
- `templates/`: premise, bible and continuity templates
