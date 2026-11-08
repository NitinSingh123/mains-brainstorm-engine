"""The three brainstorm boxes (Intro / Body / Conclusion): composing them, checking the model's labels
against what was actually written, and building the per-box review the student sees.

Everything here is deterministic code. The model (or the demo labeller) only says WHICH checklist items
it thinks are met and quotes the line that shows it; code verifies the quote is really in that box.
"""
from __future__ import annotations

import re

from . import sections as S
from . import text as T

MARK = "--- ADDED IN ATTEMPT 2 ---"
_HEAD = re.compile(r"^\[(INTRO|BODY|CONCLUSION)\]\s*$", re.M)
_WORD = re.compile(r"[A-Za-z0-9ऀ-ॿ][A-Za-z0-9ऀ-ॿ'’\-]*")


def compose(first: dict, added: dict | None = None) -> str:
    parts = []
    for s in S.SECTIONS:
        body = (first.get(s) or "").strip()
        add = ((added or {}).get(s) or "").strip()
        if add:
            body = f"{body}\n{MARK}\n{add}" if body else f"{MARK}\n{add}"
        parts.append(f"[{S.LABELS[s].upper()}]\n{body}")
    return "\n\n".join(parts)


def parse(composed: str) -> dict[str, str]:
    """composed text -> {intro, body, conclusion} (the attempt-2 marker is kept inside the box text)."""
    out = {s: "" for s in S.SECTIONS}
    pieces = _HEAD.split(composed or "")
    if len(pieces) == 1:  # legacy single-box text
        out["body"] = (composed or "").strip()
        return out
    for i in range(1, len(pieces) - 1, 2):
        out[pieces[i].lower()] = pieces[i + 1].strip()
    return out


def strip_mark(t: str) -> str:
    return "\n".join(l for l in (t or "").splitlines() if l.strip() != MARK).strip()


def words(t: str) -> int:
    return len(_WORD.findall(strip_mark(t)))


def clip_sections(d: dict, limit: int) -> dict[str, str]:
    return {s: ((d or {}).get(s) or "").strip()[:limit] for s in S.SECTIONS}


# ---------------------------------------------------------------- locating & checking labels

def locate(point_text: str, clean: dict[str, str]) -> str | None:
    """Which box a point was written in, found by the text itself (never trusted from the model)."""
    pt = " ".join(point_text.lower().split())
    for s in S.SECTIONS:
        if pt and pt in " ".join(clean[s].lower().split()):
            return s
    ps = T.stems(point_text)
    best, best_s = 0.0, None
    for s in S.SECTIONS:
        for line in clean[s].splitlines():
            j = T.jaccard(ps, T.stems(line))
            if j > best:
                best, best_s = j, s
    return best_s if best >= 0.5 else None


def _quote_ok(quote: str, box_text: str) -> bool:
    q = T.stems(quote)
    if not q:
        return False
    return len(q & T.stems(box_text)) / len(q) >= 0.6


def finalize(qmap, analysis: dict, composed: str, trust_sections: bool = False) -> dict:
    """Code-side clean-up of an analysis: real box per point, verified checklist, structure flags, box stats."""
    clean = {s: strip_mark(t) for s, t in parse(composed).items()}
    for p in analysis["points"]:
        if not trust_sections or p.get("section") not in S.SECTIONS:
            p["section"] = locate(p["text"], clean) or (p.get("section") if p.get("section") in S.SECTIONS else "body")
    raw = analysis.get("section_checks") or {}
    out = {}
    for s in S.CHECKED:
        res = {}
        for it in qmap.section_items[s]:
            c = (raw.get(s) or {}).get(it["id"]) or {}
            quote = str(c.get("quote") or "").strip()
            met = bool(c.get("met")) and bool(clean[s]) and _quote_ok(quote, clean[s])
            res[it["id"]] = {"met": met, "quote": quote if met else ""}
        out[s] = res
    analysis["section_checks"] = out
    filled = {s: words(clean[s]) > 0 for s in S.SECTIONS}
    st = analysis["structure"]
    st["has_intro_seed"], st["has_conclusion_seed"] = filled["intro"], filled["conclusion"]
    if all(filled.values()):
        st["grouped"] = True
    analysis["boxes"] = {s: {"words": words(clean[s]),
                             "points": sum(1 for p in analysis["points"] if p["section"] == s and not p.get("duplicate_of"))}
                         for s in S.SECTIONS}
    return analysis


# ---------------------------------------------------------------- review shown to the student

def _repeat_note(hist: dict | None) -> tuple[str | None, int]:
    if not hist:
        return None, 0
    missed, met = hist.get("missed", 0), hist.get("met", 0)
    total = missed + met
    if missed >= 2 and missed / total >= 0.5:
        return f"You missed this in {missed} of your last {total} attempts. It's a habit now, not a slip.", missed
    return None, missed


def _mmss(n: int) -> str:
    return f"{n // 60}:{n % 60:02d}"


def time_review(timing: dict, target: int, analysis: dict, review_items: dict) -> dict:
    total = int(timing.get("total", 0))
    per = {s: int(timing.get(s, 0)) for s in S.SECTIONS}
    over = total - target
    notes = []
    if total:
        notes.append(f"You took {_mmss(total)} against a {_mmss(target)} target" +
                     (f" ({_mmss(over)} over)." if over > 0 else " and finished on time."))
    spent = sum(per.values())
    if spent >= 20:
        top = max(per, key=per.get)
        if per[top] / spent >= 0.6:
            notes.append(f"Most of your time ({_mmss(per[top])}) went into the {S.LABELS[top]}.")
        for s in S.CHECKED:
            miss_core = any((not it["met"]) and it["tier"] == "core" for it in review_items[s])
            if miss_core and per[s] < 15:
                notes.append(f"You spent only {_mmss(per[s])} on the {S.LABELS[s]}, and its main expectation is missing. "
                             "Reserve the last 30 seconds for it.")
    return {"total": total, "target": target, "over": max(0, over), "per_box": per, "notes": notes}


def build_review(qmap, analysis: dict, sc: dict, fb: dict, hist: dict[str, dict], timing: dict | None,
                 target: int) -> dict:
    """Per-box review. Intro/Conclusion: checklist items met / missed. Body: coverage counts plus the (hinted) gaps."""
    boxes = analysis.get("boxes", {})
    checks = analysis.get("section_checks", {})
    pts = [p for p in analysis["points"] if not p.get("duplicate_of")]
    out: dict = {}
    items_by_box: dict[str, list] = {}
    for s in S.CHECKED:
        items = []
        for it in qmap.section_items[s]:
            c = (checks.get(s) or {}).get(it["id"], {"met": False, "quote": ""})
            h = hist.get(S.event_id(s, it["id"]))
            repeat, nmiss = _repeat_note(h)
            row = {"id": it["id"], "label": it["label"], "tier": it["tier"], "met": c["met"], "quote": c["quote"]}
            if not c["met"]:
                row.update({"message": it["missing"], "how": it["how"], "repeat": repeat,
                            "shape": it.get("shape") if (nmiss >= 2 and it.get("shape")) else None})
            items.append(row)
        items_by_box[s] = items
        words_n = boxes.get(s, {}).get("words", 0)
        missed_core = [i for i in items if not i["met"] and i["tier"] == "core"]
        missed_other = [i for i in items if not i["met"] and i["tier"] != "core"]
        if words_n == 0:
            summary = f"The {S.LABELS[s]} box is empty. In the exam an answer without it reads unfinished."
        elif not missed_core and not missed_other:
            summary = f"Your {S.LABELS[s]} covers everything we look for."
        elif missed_core:
            summary = f"Your {S.LABELS[s]} is missing its main expectation."
        else:
            summary = f"Your {S.LABELS[s]} has the basics; it can be stronger."
        out[s] = {"label": S.LABELS[s], "words": words_n, "empty": words_n == 0, "summary": summary, "items": items}

    sec_of = {p["id"]: p["section"] for p in analysis["points"]}
    body_pts = [p for p in pts if p["section"] == "body"]
    anchored = sum(1 for p in body_pts if p.get("evidence"))
    labels = sum(1 for p in body_pts if p["relevance"] == "relevant" and p["quality"] == "label")
    off = sum(1 for p in body_pts if p["relevance"] != "relevant")
    core_open, strong_open = len(sc["gaps"]["core"]), len(sc["gaps"]["strong"])
    facts = []
    if not body_pts:
        summary = "The Body box is empty. That's where most of the marks are."
    else:
        facts.append(f"{len(body_pts)} point(s) in the Body, {anchored} with a concrete anchor (Article, case, report, data).")
        if labels:
            facts.append(f"{labels} bare label(s) need a detail.")
        if off:
            facts.append(f"{off} point(s) don't answer this question.")
        facts.append(f"Across the whole page, {core_open} main area(s) of the question are still untouched" +
                     (f", plus {strong_open} further area(s)." if strong_open else "."))
        summary = " ".join(facts)
    out["body"] = {"label": "Body", "words": boxes.get("body", {}).get("words", 0), "empty": not body_pts, "summary": summary,
                   "gaps": fb.get("gaps", []), "fact_checks": fb.get("fact_checks", []),
                   "sharpen": [x for x in fb.get("sharpen", []) if sec_of.get(x["point_id"]) == "body"],
                   "got_right": [x for x in fb.get("got_right", []) if sec_of.get(x["point_id"]) == "body"]}
    wb = boxes.get("body", {}).get("words", 0)
    wi, wc = boxes.get("intro", {}).get("words", 0), boxes.get("conclusion", {}).get("words", 0)
    if wi + wb + wc >= 40 and (wi + wc) / (wi + wb + wc) > 0.5:
        out["body"]["balance"] = "Your Intro and Conclusion hold more than half of what you wrote. The Body is where the marks are."
    out["time"] = time_review(timing or {}, target, analysis, items_by_box)
    return out


def box_delta(qmap, a1: dict, a2: dict) -> dict:
    """Which Intro/Conclusion checklist items were missed in attempt 1 and fixed in attempt 2 (and the reverse)."""
    out = {}
    for s in S.CHECKED:
        fixed, still = [], []
        for it in qmap.section_items[s]:
            m1 = (a1.get("section_checks", {}).get(s, {}).get(it["id"]) or {}).get("met", False)
            m2 = (a2.get("section_checks", {}).get(s, {}).get(it["id"]) or {}).get("met", False)
            if not m1 and m2:
                fixed.append(it["label"])
            elif not m2 and it["tier"] != "bonus":
                still.append({"label": it["label"], "tier": it["tier"], "how": it["how"]})
        out[s] = {"label": S.LABELS[s], "fixed": fixed, "still_missing": still}
    return out
