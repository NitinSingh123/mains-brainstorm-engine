"""DEMO-MODE labeller: keyword matching against the question map. NOT real evaluation.

It exists so you can click through the whole loop (timer, feedback, second attempt, delta,
profile) with no API key and no cost. It returns the same JSON shape the real model returns,
so everything downstream (scoring, hints, events) is exercised exactly as in live mode.
Its judgements are crude: it matches words, it cannot judge reasoning or check facts.
"""
from __future__ import annotations

import re

from . import boxes as B
from . import sections as S
from . import text as T
from .maps import QuestionMap

MARK = B.MARK
LINK_RE = re.compile(r"(→|->|=>|\bbecause\b|\bleads? to\b|\bhence\b|\btherefore\b|\bso that\b)", re.I)
BULLET_RE = re.compile(r"^\s*(?:[-*•–]+|\d+[.)])\s*")
TIER_RANK = {"core": 2, "strong": 1, "bonus": 0}


def _lines(raw: str) -> list[tuple[str, bool]]:
    out, new = [], False
    for line in raw.splitlines():
        s = line.strip()
        if not s:
            continue
        if s == MARK:
            new = True
            continue
        s = BULLET_RE.sub("", s).strip()
        s = re.sub(r"^intro\s*:\s*", "", s, flags=re.I)
        if not s or (s.endswith(":") and len(s.split()) <= 3):
            continue  # a bare heading like "Body:" carries no point
        out.append((s, new))
    return out


def _decode_check(qmap: QuestionMap, decode_text: str) -> dict:
    verbs = [str(d.get("verb", "")).lower() for d in qmap.directives if d.get("verb")]
    dt = (decode_text or "").lower()
    if not dt.strip():
        return {"directives_identified": [], "missed_directives": verbs, "misread": False, "drifts": False,
                "comment": "You skipped the decode. Write one line: what is each directive asking you to do?"}
    identified = [v for v in verbs if v in dt]
    missed = [v for v in verbs if v not in identified]
    overlap = T.stems(qmap.question) & T.stems(decode_text)
    misread = len(overlap) == 0
    comment = ""
    if misread:
        comment = "Your decode shares almost no words with the question. Re-read it."
    elif missed:
        comment = "Your decode does not mention: " + ", ".join(missed) + "."
    return {"directives_identified": identified, "missed_directives": missed, "misread": misread,
            "drifts": False, "comment": comment}


_WAY = re.compile(r"\b(should|must|need(?:s|ed)? to|ensure|reform|recommend|adopt|strengthen|codify|establish|set up|amend|make|introduce|frame|mandate|bring|enact|fix|clarify|limit|guideline|protocol|mechanism)", re.I)
_BAL = re.compile(r"\b(however|but|although|though|while|whereas|yet|on the other hand|trade-?off|balance|both|at the same time|without)\b", re.I)
_VAL = re.compile(r"\b(constitution\w*|democra\w*|federal\w*|cooperative|sdg\w*|ethic\w*|justice|dignity|vision|spirit|trust|values?|principle\w*|rule of law|welfare state)\b", re.I)
_ANCHOR = re.compile(r"(\bart(?:icle)?\.?\s*\d+|\b(?:19|20)\d{2}\b|\bcommittee\b|\bcommission\b|\breport\b|\bv\.?\s|\bact\b|\bscheme\b|\bmission\b|\d+\s*%|\bcase\b|\bjudgment\b)", re.I)
_DEF = re.compile(r"\b(is|are|means|refers? to|defined|denotes|implies|constitutes|stands for|essentially)\b", re.I)


def _demo_checks(qmap: QuestionMap, boxes: dict[str, str]) -> dict:
    """Crude keyword stand-ins for the model's judgement of the Intro and Conclusion checklists."""
    q = T.stems(qmap.question)
    out = {}
    for sec in S.CHECKED:
        lines = [l for l, _n in _lines(boxes[sec])]
        res = {}
        for it in qmap.section_items[sec]:
            quote, met = "", False
            for line in lines:
                ws = len(line.split())
                ov = len(T.stems(line) & q)
                ok = False
                iid = it["id"]
                if iid == "frames_question":
                    ok = ws >= 6 and ov >= 1
                elif iid == "anchor":
                    ok = bool(_ANCHOR.search(line)) or bool(T.proper_nouns(line))
                elif iid == "way_forward":
                    ok = ws >= 6 and bool(_WAY.search(line))
                elif iid == "balanced":
                    ok = ws >= 5 and bool(_BAL.search(line))
                elif iid == "links_back":
                    ok = ws >= 5 and ov >= 2
                elif iid == "value_add":
                    ok = bool(_VAL.search(line))
                else:  # a map-defined item: generic word overlap with the item's own wording
                    ok = ws >= 5 and len(T.stems(line) & T.stems(it["label"] + " " + it.get("judge", ""))) >= 2
                if ok:
                    quote, met = line, True
                    break
            res[it["id"]] = {"met": met, "quote": quote}
        out[sec] = res
    return out


def demo_analyse(qmap: QuestionMap, decode_text: str, raw: str) -> dict:
    dims = qmap.dimensions
    dim_stems = {d: T.stems(" ".join([dims[d]["label"], dims[d]["trigger"]] + [e["text"] for e in dims[d].get("evidence", [])]))
                 for d in dims}
    dim_label = {d: T.stems(dims[d]["label"]) for d in dims}
    dim_proper = {d: {T.stem(w) for w in T.proper_nouns(" ".join(e["text"] for e in dims[d].get("evidence", [])))} for d in dims}
    dim_articles = {d: T.article_refs(" ".join(e["text"] for e in dims[d].get("evidence", []))
                                      + " " + dims[d]["label"]) for d in dims}
    all_articles = set().union(*dim_articles.values()) if dim_articles else set()
    all_proper = set().union(*dim_proper.values()) if dim_proper else set()
    anti_stems = T.stems(" ".join(a.get("pattern", "") for a in qmap.anti_patterns))
    boxes = B.parse(raw)

    points, kept_stems = [], []
    for sec in S.SECTIONS:
      for line, is_new in _lines(boxes[sec]):
        lt = T.stems(line)
        arts = T.article_refs(line)
        # Weighted overlap: shared words 1 each, article numbers and case/place names +1 extra.
        best, best_key = None, (0, 0, 0)
        for order, d in enumerate(qmap.dimension_order):
            shared = lt & dim_stems[d]
            # words in the dimension's LABEL (its one-line summary) count extra: they name the concept itself
            sc = len(shared) + len(arts & dim_articles[d]) + len(lt & dim_proper[d]) + len(lt & dim_label[d])
            key = (sc, TIER_RANK[dims[d]["tier"]], -order)
            if sc > 0 and key > best_key:
                best, best_key = d, key
        anti = len(lt & anti_stems)
        score = best_key[0]

        if score >= 2 and not (anti >= 3 and anti > score):
            maps_to, relevance = best, "relevant"
        elif anti >= 2:
            maps_to, relevance = None, "tangential"
        elif score == 1:
            maps_to, relevance = "unmapped_relevant", "relevant"  # benefit of the doubt; queued for human review
        else:
            maps_to, relevance = None, "irrelevant"

        words = len(line.split())
        has_anchor = bool(arts) or bool(re.search(r"\d{3,4}", line)) or bool(lt & all_proper)
        if LINK_RE.search(line) and words >= 6:
            quality = "analytical"
        elif has_anchor or words >= 5:
            quality = "specific"
        else:
            quality = "label"

        evidence = []
        if relevance == "relevant":
            for a in sorted(arts):
                evidence.append({"anchor": f"Art {a}", "status": "accurate" if a in all_articles else "unverifiable"})
            for w in re.findall(r"[A-Za-z]{4,}", line):
                if T.stem(w.lower()) in all_proper:
                    evidence.append({"anchor": w, "status": "accurate"})

        dup = None
        for prev in points:
            if prev["maps_to"] == maps_to and maps_to not in (None, "unmapped_relevant") and \
                    T.jaccard(lt, T.stems(prev["text"])) >= 0.6:
                dup = prev["id"]
                break
        pid = f"p{len(points) + 1}"
        points.append({"id": pid, "text": line, "section": sec, "maps_to": maps_to, "relevance": relevance,
                       "quality": quality, "evidence": evidence, "duplicate_of": dup, "parroted": False,
                       "new_in_attempt2": is_new})

    raw_lines = [l.strip() for l in boxes["body"].splitlines() if l.strip() and l.strip() != MARK]
    headings = sum(1 for l in raw_lines if l.endswith(":"))
    structure = {
        "grouped": headings >= 2,
        "ordered": sum(1 for l in raw_lines if re.match(r"^\d+[.)]", l)) >= 3,
        "top_marked": any(("★" in l or "*" in l.strip("-* ").replace("* ", "")) or re.search(r"\bimp\b", l, re.I) for l in raw_lines),
        "has_intro_seed": bool(boxes["intro"].strip()),
        "has_conclusion_seed": bool(boxes["conclusion"].strip()),
    }
    return {"decode_check": _decode_check(qmap, decode_text), "points": points, "structure": structure,
            "section_checks": _demo_checks(qmap, boxes)}
