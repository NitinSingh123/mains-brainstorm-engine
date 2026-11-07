"""The student's own notes. Used in two careful ways (docs/01 section 6):
  1. A level-3 hint can POINT at a note heading ("your note 'Polity', section 'X'") — never quote it.
  2. A note that covers a concept counts as evidence the concept was `studied`. It never adds to a score.
"""
from __future__ import annotations

import re

from . import text as T
from .maps import QuestionMap

HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+")
MIN_OVERLAP = 3  # shared stems needed before a note section is considered to cover a concept


def sections(note: dict) -> list[tuple[str, str]]:
    """[(heading, text)] — markdown headings if present, otherwise paragraphs."""
    body, title = note.get("body", ""), note.get("title", "Untitled")
    secs, head, cur = [], None, []
    has_headings = any(HEADING_RE.match(l) for l in body.splitlines())
    if has_headings:
        for line in body.splitlines():
            if HEADING_RE.match(line):
                if head is not None or "".join(cur).strip():
                    secs.append((head or title, "\n".join(cur)))
                head, cur = HEADING_RE.sub("", line).strip(), []
            else:
                cur.append(line)
        if head is not None or "".join(cur).strip():
            secs.append((head or title, "\n".join(cur)))
    else:
        for para in re.split(r"\n\s*\n", body):
            para = para.strip()
            if para:
                first = para.splitlines()[0].strip()
                secs.append((first[:60] + ("…" if len(first) > 60 else ""), para))
    return secs


def find_ref(qmap: QuestionMap, dim_id: str, notes: list[dict]) -> dict | None:
    """Best matching note section for a dimension, or None. Returns pointers only, never content."""
    kw = {T.stem(k) for k in qmap.keywords(dim_id)}
    best, best_score = None, 0
    for n in notes:
        for head, body in sections(n):
            score = len(kw & T.stems(head + " " + body))
            if score > best_score:
                best, best_score = {"note_id": n.get("id"), "note_title": n.get("title"), "heading": head}, score
    return best if best_score >= MIN_OVERLAP else None


def studied_dimensions(qmaps: dict[str, QuestionMap], notes: list[dict]) -> set[tuple[str, str]]:
    out = set()
    for qid, qm in qmaps.items():
        for d in qm.dimension_order:
            if find_ref(qm, d, notes):
                out.add((qid, d))
    return out
