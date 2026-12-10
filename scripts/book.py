#!/usr/bin/env python3
"""Bookkeeping helper for the book harness.

Claude does the writing; this script does the deterministic parts:
project scaffolding, progress state, word counts, context briefs, export.

Usage:
  python3 scripts/book.py new <slug> --title T [--genre G] [--words N] [--chapters N] [--autonomy checkpoints|auto]
  python3 scripts/book.py use <slug>                 # set the active book
  python3 scripts/book.py status [--brief]           # progress table
  python3 scripts/book.py set <ch> <status>          # planned|drafted|reviewed|revised|final
  python3 scripts/book.py next                       # next chapter that needs work
  python3 scripts/book.py brief <ch>                 # build the drafting context pack for a chapter
  python3 scripts/book.py wc <ch>                    # chapter word count vs target
  python3 scripts/book.py phase <phase>              # record pipeline phase
  python3 scripts/book.py assemble                   # stitch chapters into manuscript/book.md
  python3 scripts/book.py export [epub docx pdf]     # pandoc export (default: epub docx)
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOKS = ROOT / "books"
ACTIVE = BOOKS / ".active"
STATUSES = ["planned", "drafted", "reviewed", "revised", "final"]
PHASES = ["premise", "bible", "outline", "drafting", "polishing", "done"]


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def active_slug():
    if not ACTIVE.exists():
        die("no active book. Run: python3 scripts/book.py new <slug> --title '...'")
    return ACTIVE.read_text().strip()


def book_dir(slug=None):
    d = BOOKS / (slug or active_slug())
    if not d.exists():
        die(f"book '{d.name}' not found in {BOOKS}")
    return d


def load(path):
    return json.loads(path.read_text())


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def words(path):
    if not path.exists():
        return 0
    text = path.read_text()
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    return len(re.findall(r"\b[\w'’-]+\b", text))


def ch_file(d, n):
    return d / "drafts" / f"ch{int(n):02d}.md"


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- commands

def cmd_new(a):
    slug = re.sub(r"[^a-z0-9-]+", "-", a.slug.lower()).strip("-")
    d = BOOKS / slug
    if d.exists():
        die(f"{d} already exists")
    for sub in ["bible", "outline", "drafts", "reviews", "state", "manuscript"]:
        (d / sub).mkdir(parents=True)
    tpl = ROOT / "templates"
    for name in ["style.md", "characters.md", "world.md", "themes.md"]:
        shutil.copy(tpl / "bible" / name, d / "bible" / name)
    shutil.copy(tpl / "premise.md", d / "premise.md")
    shutil.copy(tpl / "continuity.md", d / "state" / "continuity.md")
    (d / "state" / "summaries.md").write_text("# Chapter summaries\n\n")
    save(d / "config.json", {
        "title": a.title,
        "author": a.author,
        "genre": a.genre,
        "target_words": a.words,
        "chapters": a.chapters,
        "autonomy": a.autonomy,
        "max_revision_passes": 2,
        "review_pass_score": 8,
        "context_tail_words": 1200,
        "created": now(),
    })
    save(d / "state" / "progress.json", {
        "phase": "premise",
        "chapters": {},
        "log": [{"at": now(), "event": "created"}],
    })
    BOOKS.mkdir(exist_ok=True)
    ACTIVE.write_text(slug)
    print(f"created books/{slug} (now active)")


def cmd_use(a):
    book_dir(a.slug)
    ACTIVE.write_text(a.slug)
    print(f"active book: {a.slug}")


def progress(d):
    return load(d / "state" / "progress.json")


def sync_chapters(d, prog):
    """Make sure every outlined chapter has a progress entry."""
    for f in sorted((d / "outline").glob("ch[0-9][0-9].md")):
        n = str(int(f.stem[2:]))
        prog["chapters"].setdefault(n, {"status": "planned", "passes": 0})
    return prog


def cmd_status(a):
    d = book_dir()
    cfg = load(d / "config.json")
    prog = sync_chapters(d, progress(d))
    save(d / "state" / "progress.json", prog)
    chs = sorted(prog["chapters"].items(), key=lambda kv: int(kv[0]))
    total = sum(words(ch_file(d, n)) for n, _ in chs)
    target = cfg.get("target_words") or 0
    pct = f"{100 * total / target:.0f}%" if target else "n/a"
    counts = {s: sum(1 for _, c in chs if c["status"] == s) for s in STATUSES}
    print(f"Book: {cfg['title']} ({d.name}) | genre: {cfg.get('genre') or '-'} | autonomy: {cfg['autonomy']}")
    print(f"Phase: {prog['phase']} | words: {total:,}/{target:,} ({pct}) | "
          f"chapters outlined: {len(chs)}/{cfg.get('chapters') or '?'}")
    print("Chapters: " + ", ".join(f"{k} {v}" for k, v in counts.items() if v) if chs else "Chapters: none outlined yet")
    mp = cfg.get("max_revision_passes", 2)
    nxt = next_chapter(prog, mp)
    print(f"Next: {nxt or 'outline the book first'}")
    fl = flagged(prog, mp)
    if fl:
        print(f"Flagged (hit max passes without passing review, needs your eyes): chapters {', '.join(sorted(fl, key=int))}")
    if a.brief:
        return
    print()
    print(f"{'ch':>3}  {'status':<9} {'words':>7}  passes  score")
    for n, c in chs:
        print(f"{n:>3}  {c['status']:<9} {words(ch_file(d, n)):>7,}  {c.get('passes', 0):>6}  {c.get('score', '-')}")


def next_chapter(prog, max_passes=2):
    """Loop per chapter: draft -> review -> (revise -> review)* until it passes or hits max passes."""
    chs = sorted(prog["chapters"].items(), key=lambda kv: int(kv[0]))
    for n, c in chs:
        exhausted = c.get("passes", 0) >= max_passes
        if c["status"] == "planned":
            return f"draft chapter {n}"
        if c["status"] == "drafted":
            return f"review chapter {n}"
        if c["status"] == "reviewed" and not c.get("passed") and not exhausted:
            return f"revise chapter {n}"
        if c["status"] == "revised":  # every revision gets re-reviewed, even the last one
            return f"review chapter {n}"
    if chs:
        return "polish / export"
    return None


def flagged(prog, max_passes):
    return [n for n, c in prog["chapters"].items()
            if not c.get("passed") and c.get("passes", 0) >= max_passes]


def cmd_next(a):
    d = book_dir()
    prog = sync_chapters(d, progress(d))
    save(d / "state" / "progress.json", prog)
    mp = load(d / "config.json").get("max_revision_passes", 2)
    print(next_chapter(prog, mp) or "outline the book first")


def cmd_set(a):
    if a.status not in STATUSES:
        die(f"status must be one of {STATUSES}")
    d = book_dir()
    prog = sync_chapters(d, progress(d))
    c = prog["chapters"].setdefault(str(int(a.chapter)), {"status": "planned", "passes": 0})
    c["status"] = a.status
    if a.score is not None:
        c["score"] = a.score
        c["passed"] = a.score >= load(d / "config.json")["review_pass_score"]
    if a.status == "revised":
        c["passes"] = c.get("passes", 0) + 1
    c["words"] = words(ch_file(d, a.chapter))
    prog["log"].append({"at": now(), "event": f"ch{a.chapter} -> {a.status}" +
                        (f" (score {a.score})" if a.score is not None else "")})
    save(d / "state" / "progress.json", prog)
    print(f"chapter {a.chapter}: {a.status}" + (f", score {a.score}" if a.score is not None else ""))


def cmd_phase(a):
    if a.phase not in PHASES:
        die(f"phase must be one of {PHASES}")
    d = book_dir()
    prog = progress(d)
    prog["phase"] = a.phase
    prog["log"].append({"at": now(), "event": f"phase -> {a.phase}"})
    save(d / "state" / "progress.json", prog)
    print(f"phase: {a.phase}")


def cmd_brief(a):
    """Assemble a bounded context pack so a drafter never needs the whole book."""
    d = book_dir()
    cfg = load(d / "config.json")
    n = int(a.chapter)
    plan = d / "outline" / f"ch{n:02d}.md"
    if not plan.exists():
        die(f"no outline for chapter {n} ({plan})")
    parts = [f"# Drafting brief: {cfg['title']}, chapter {n}\n",
             f"Target length for this chapter: ~{chapter_target(cfg)} words.\n"]

    def section(title, path):
        text = re.sub(r"<!--.*?-->\n?", "", path.read_text(), flags=re.S).strip() if path.exists() else ""
        if text:
            parts.append(f"\n---\n## {title}\n\n{text}\n")

    section("Style guide", d / "bible" / "style.md")
    arc = arc_summary(d / "outline" / "outline.md")
    if arc:
        parts.append(f"\n---\n## Book arc (summary)\n\n{arc}\n")
    else:
        section("Book outline (arc)", d / "outline" / "outline.md")
    section("Story so far (chapter summaries)", d / "state" / "summaries.md")
    section("Current story state (continuity)", d / "state" / "continuity.md")
    section(f"THIS CHAPTER'S PLAN (chapter {n})", plan)
    nxt = d / "outline" / f"ch{n + 1:02d}.md"
    section(f"Next chapter's plan (for setup only, do not write it)", nxt)

    prev = ch_file(d, n - 1)
    if prev.exists():
        tail_n = cfg.get("context_tail_words", 1200)
        toks = prev.read_text().split()
        tail = " ".join(toks[-tail_n:])
        parts.append(f"\n---\n## End of previous chapter (last ~{tail_n} words; match voice and pick up from here)\n\n…{tail}\n")

    parts.append("\n---\nCharacter and world details: read bible/characters.md and bible/world.md "
                 "as needed for anyone or anywhere that appears in this chapter.\n")
    out = d / "state" / f"brief-ch{n:02d}.md"
    out.write_text("".join(parts))
    print(f"wrote {out.relative_to(ROOT)} ({words(out):,} words)")


def arc_summary(path):
    """Return just the '## Arc summary' section of outline.md, if the outliner wrote one."""
    if not path.exists():
        return ""
    m = re.search(r"^## Arc summary\s*\n(.*?)(?=^## |\Z)", path.read_text(), flags=re.M | re.S)
    return m.group(1).strip() if m else ""


def cmd_wc(a):
    d = book_dir()
    cfg = load(d / "config.json")
    n = words(ch_file(d, a.chapter))
    t = chapter_target(cfg)
    lo, hi = int(t * 0.85), int(t * 1.15)
    verdict = "OK" if lo <= n <= hi else ("SHORT" if n < lo else "LONG")
    print(f"chapter {a.chapter}: {n:,} words (target {t:,}, allowed {lo:,}-{hi:,}) {verdict}")


def chapter_target(cfg):
    if cfg.get("target_words") and cfg.get("chapters"):
        return int(round(cfg["target_words"] / cfg["chapters"], -2))
    return 3000


def cmd_assemble(a):
    d = book_dir()
    cfg = load(d / "config.json")
    files = sorted((d / "drafts").glob("ch[0-9][0-9].md"))
    if not files:
        die("no chapters drafted yet")
    out = [f"---\ntitle: \"{cfg['title']}\"\n"]
    if cfg.get("author"):
        out.append(f"author: \"{cfg['author']}\"\n")
    out.append("---\n\n")
    for f in files:
        text = re.sub(r"<!--.*?-->", "", f.read_text(), flags=re.S).strip()
        if not text.startswith("#"):
            text = f"# Chapter {int(f.stem[2:])}\n\n{text}"
        out.append(text + "\n\n")
    dest = d / "manuscript" / "book.md"
    dest.write_text("".join(out))
    print(f"assembled {len(files)} chapters -> {dest.relative_to(ROOT)} ({words(dest):,} words)")
    return dest


def cmd_export(a):
    src = cmd_assemble(a)
    if not shutil.which("pandoc"):
        die("pandoc not installed; manuscript/book.md is ready to convert manually")
    for fmt in a.formats or ["epub", "docx"]:
        dest = src.with_suffix(f".{fmt}")
        cmd = ["pandoc", str(src), "-o", str(dest), "--toc"]
        if fmt == "epub":
            cmd += ["--split-level=1"]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            print(f"{fmt}: failed: {r.stderr.strip()[:300]}")
        else:
            print(f"{fmt}: {dest.relative_to(ROOT)}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    n = sp.add_parser("new")
    n.add_argument("slug")
    n.add_argument("--title", required=True)
    n.add_argument("--author", default="")
    n.add_argument("--genre", default="")
    n.add_argument("--words", type=int, default=90000)
    n.add_argument("--chapters", type=int, default=30)
    n.add_argument("--autonomy", choices=["checkpoints", "auto"], default="checkpoints")
    n.set_defaults(f=cmd_new)
    u = sp.add_parser("use"); u.add_argument("slug"); u.set_defaults(f=cmd_use)
    s = sp.add_parser("status"); s.add_argument("--brief", action="store_true"); s.set_defaults(f=cmd_status)
    sp.add_parser("next").set_defaults(f=cmd_next)
    st = sp.add_parser("set"); st.add_argument("chapter"); st.add_argument("status")
    st.add_argument("--score", type=float); st.set_defaults(f=cmd_set)
    ph = sp.add_parser("phase"); ph.add_argument("phase"); ph.set_defaults(f=cmd_phase)
    b = sp.add_parser("brief"); b.add_argument("chapter"); b.set_defaults(f=cmd_brief)
    w = sp.add_parser("wc"); w.add_argument("chapter"); w.set_defaults(f=cmd_wc)
    sp.add_parser("assemble").set_defaults(f=cmd_assemble)
    e = sp.add_parser("export"); e.add_argument("formats", nargs="*"); e.set_defaults(f=cmd_export)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
