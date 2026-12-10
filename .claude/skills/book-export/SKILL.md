---
name: book-export
description: Assemble the active book's chapters into a manuscript and export to EPUB/DOCX/PDF.
argument-hint: "[epub docx pdf]"
disable-model-invocation: true
---

1. Run `python3 scripts/book.py status --brief`. If any chapter is not yet drafted, warn the author and ask whether to export a partial manuscript.
2. Run `python3 scripts/book.py export $ARGUMENTS`. With no formats given, it defaults to epub and docx. PDF needs a LaTeX engine; if PDF fails, say so and offer DOCX instead.
3. Report the output paths and the total word count.
