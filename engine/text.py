"""Small text helpers shared by the demo labeller, hint-leak guard and notes matcher."""
from __future__ import annotations

import re

STOP = set(
    "the of and to a in is for on with as by that this from or an be at it are was were has have not but "
    "their which can may also into more than all any its who what when where why how about over under "
    "your you our out off one two per via vs".split()
)

# Capitalised words that are too generic to count as an "anchor" (a case, a commission...).
GENERIC_CAPS = {
    "state", "states", "governor", "governors", "union", "india", "indian", "council", "ministers",
    "president", "bill", "bills", "assembly", "house", "court", "constitution", "examples", "example",
    "recent", "verify", "report", "cases", "case", "article", "committee", "commission", "centre",
    "special", "sixth", "schedule", "presidential", "reference", "opinion", "emphasis", "exact",
    "holding", "before", "removal", "dissolution", "government", "judicial", "judicially",
}

ART_RE = re.compile(r"\bart(?:icle)?s?\.?\s*(\d{1,3}[a-z]?)", re.I)
_WORD_RE = re.compile(r"[a-z0-9]+")


def tokens(s: str, min_len: int = 4) -> list[str]:
    """Meaningful lowercase tokens: words >= min_len, plus numbers like 356 / 161 / 2017."""
    out = []
    for t in _WORD_RE.findall((s or "").lower()):
        if t in STOP:
            continue
        if len(t) >= min_len or re.fullmatch(r"\d{2,4}[a-z]?", t):
            out.append(t)
    return out


def stem(t: str) -> str:
    """Crude stem: first 6 letters of long words, so 'appointees' ~ 'appointment', 'politicisation' ~ 'political'."""
    return t[:6] if t.isalpha() and len(t) > 6 else t


def stems(s: str) -> set[str]:
    return {stem(t) for t in tokens(s)}


def article_refs(s: str) -> set[str]:
    """{'356', '163', ...} — article numbers mentioned in a string."""
    return {m.lower() for m in ART_RE.findall(s or "")}


def proper_nouns(s: str) -> set[str]:
    """Capitalised words (case names, commissions, places) minus generic ones, lowercased."""
    words = re.findall(r"\b[A-Z][a-z]{3,}\b", s or "")
    return {w.lower() for w in words if w.lower() not in GENERIC_CAPS}


def quoted_phrases(trigger: str) -> list[str]:
    """Pull the quoted words out of a map `trigger` field, ignoring the explanatory parenthetical."""
    found = re.findall(r'"([^"]+)"', trigger or "")
    if found:
        return found
    return [re.sub(r"\([^)]*\)", "", trigger or "").strip()]


def jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)
