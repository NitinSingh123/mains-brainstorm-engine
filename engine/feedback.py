"""FEEDBACK step: scores + gaps -> the attempt-1 feedback, the attempt-2 delta and the final reveal.

Attempt-1 feedback follows docs/01 section 5: what you got right, (decode check), at most 3
gaps at the LOWEST hint level that might work, at most 2 sharpening questions, a fact check
only if a wrong anchor was found, then "your turn". No score, no model answer, no full map.

The hint wording comes from an LLM when live, with a code-side leak guard: a level 1/2 hint
that contains a case name or article number from the map is thrown away and replaced by a
template hint. With no API key, template hints are used throughout.
"""
from __future__ import annotations

import json
import re

from . import llm
from . import notes as notes_mod
from . import schema
from . import text as T
from .analyse import prompt_version, read_prompt
from .maps import QuestionMap, is_verified
from .score import QUALITY_RANK

TIER_RANK = {"core": 2, "strong": 1, "bonus": 0}


def hint_level_for(prior_misses: int) -> int:
    """Start gentle. Escalate only when the same gap keeps surviving across sessions."""
    return 1 if prior_misses < 2 else 2 if prior_misses < 4 else 3


def trigger_words(qmap: QuestionMap, dim_id: str) -> list[str]:
    return T.quoted_phrases(qmap.dimensions[dim_id]["trigger"])


def _quoted(phrases: list[str]) -> str:
    return " and ".join(f"“{p}”" for p in phrases)


def plan_feedback(qmap: QuestionMap, analysis: dict, sc: dict, prior_misses: dict[str, int],
                  user_notes: list[dict]) -> dict:
    gaps = []
    for did in sc["gaps"]["core"][:3]:  # attempt 1: core gaps only, never more than 3
        level = hint_level_for(prior_misses.get(did, 0))
        ref = notes_mod.find_ref(qmap, did, user_notes) if (level >= 2 and user_notes) else None
        gaps.append({"dimension_id": did, "level": level, "note_ref": ref})

    def rank(p):
        tier = qmap.dimensions[p["maps_to"]]["tier"]
        return (-TIER_RANK[tier], -QUALITY_RANK[p["quality"]])

    good = [p for p in analysis["points"] if not p["duplicate_of"] and p["relevance"] == "relevant"
            and p["maps_to"] in qmap.dimensions]
    good.sort(key=rank)
    return {
        "gate": sc["gate"],
        "gaps": gaps,
        "got_right": [p["id"] for p in good[:2]],
        "sharpen": sc["label_point_ids"][:2],
        "fact_flags": sc["fact_flags"][:2],
        "star_top_n": sc["star_top_n"],
    }


# ---- template (no-LLM) wording -------------------------------------------------------------

def template_hint(qmap: QuestionMap, gap: dict) -> str:
    d = qmap.dimensions[gap["dimension_id"]]
    quoted = _quoted(trigger_words(qmap, gap["dimension_id"]))
    if gap["level"] == 1:
        return f"Look again at the words {quoted} in the question. What kind of point should those words make you go looking for?"
    ref = gap.get("note_ref")
    if gap["level"] == 2:
        demand = qmap.demands[d["demand"]]["text"]
        base = (f"The part of the question about “{demand}” has more in it than your page shows. "
                "Which different angle under it have you not touched yet?")
        if ref:
            base += f" Your own notes have something on this, under “{ref['heading']}” in “{ref['note_title']}”."
        return base
    if ref:
        return f"Your note “{ref['note_title']}” has a section “{ref['heading']}”. What does it say that applies here?"
    return f"Think of a real, recent situation connected to {quoted}. What happened, and which part of the topic did it involve?"


def leaks(qmap: QuestionMap, dim_id: str, hint: str) -> bool:
    """True if a hint names a case/article/committee that would give the point away."""
    h = hint.lower()
    for term in qmap.anchor_terms(dim_id):
        if term.startswith("art "):
            if re.search(rf"\bart(?:icle)?\.?\s*{re.escape(term[4:])}\b", h):
                return True
        elif re.search(rf"\b{re.escape(term)}\b", h):
            return True
    return False


# ---- LLM wording ---------------------------------------------------------------------------

def _llm_feedback(qmap: QuestionMap, analysis: dict, plan: dict) -> tuple[dict | None, dict]:
    meta = {"mode": "template", "model": "", "tokens_in": 0, "tokens_out": 0, "tokens_cached": 0,
            "latency_ms": 0, "retries": 0, "prompt_version": "template"}
    if not llm.is_live():
        return None, meta
    pts = {p["id"]: p for p in analysis["points"]}

    def label_of(p):
        return qmap.dimensions[p["maps_to"]]["label"] if p.get("maps_to") in qmap.dimensions else None

    payload = {
        "question": qmap.question,
        "gaps": [{
            "dimension_id": g["dimension_id"], "level": g["level"],
            "dimension_label_confidential": qmap.dimensions[g["dimension_id"]]["label"],
            "trigger_words": trigger_words(qmap, g["dimension_id"]),
            "demand": qmap.demands[qmap.dimensions[g["dimension_id"]]["demand"]]["text"],
            "note_ref": g["note_ref"],
            "must_not_mention": sorted(qmap.anchor_terms(g["dimension_id"])),
        } for g in plan["gaps"]],
        "strong_points": [{"point_id": i, "text": pts[i]["text"], "covers": label_of(pts[i])} for i in plan["got_right"]],
        "label_points": [{"point_id": i, "text": pts[i]["text"], "about": label_of(pts[i])} for i in plan["sharpen"]],
        "fact_flags": [{"point_id": f["point_id"], "anchor": f["anchor"]} for f in plan["fact_flags"]],
        "star_top_n": plan["star_top_n"],
    }
    blocks = [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=1)}]
    gap_ids = [g["dimension_id"] for g in plan["gaps"]]
    errors: list[str] = []
    meta.update({"mode": "live", "model": llm.model_name(), "prompt_version": prompt_version("feedback.md")})
    for attempt in range(2):
        use = blocks if attempt == 0 else blocks + [{"type": "text", "text":
            "Your previous reply was invalid: " + "; ".join(errors[:5]) + ". Return ONLY the corrected JSON."}]
        try:
            r = llm.call(read_prompt("feedback.md"), use, max_tokens=1500, temperature=0.3)
        except llm.LLMError as e:
            meta["error"] = str(e)
            return None, meta
        for k in ("tokens_in", "tokens_out", "tokens_cached", "latency_ms"):
            meta[k] += r[k]
        try:
            obj = llm.extract_json(r["text"])
        except ValueError as e:
            errors = [f"not valid JSON ({e})"]
            meta["retries"] += 1
            continue
        errors = schema.validate_feedback(obj, gap_ids, set(pts))
        if not errors:
            return obj, meta
        meta["retries"] += 1
    meta["error"] = "; ".join(errors[:3])
    return None, meta


def build_feedback(qmap: QuestionMap, analysis: dict, plan: dict) -> tuple[dict, dict]:
    """Returns (feedback, meta). Internal dimension ids are kept for the server; strip before sending to the UI."""
    pts = {p["id"]: p for p in analysis["points"]}
    comment = analysis["decode_check"].get("comment", "")
    if plan["gate"] == 0:
        return ({"gate": 0, "decode_comment": comment or "You may be answering a different question. Re-read it slowly.",
                 "got_right": [], "gaps": [], "sharpen": [], "fact_checks": [], "star_top_n": None,
                 "your_turn": "Write your decode again in one line, then brainstorm again.", "source": "template"},
                {"mode": "template", "model": "", "tokens_in": 0, "tokens_out": 0, "tokens_cached": 0,
                 "latency_ms": 0, "retries": 0, "prompt_version": "template"})

    ai, meta = _llm_feedback(qmap, analysis, plan)
    ai_gaps = {g["dimension_id"]: g for g in (ai or {}).get("gaps", [])}

    gaps = []
    for g in plan["gaps"]:
        did = g["dimension_id"]
        hint, src = template_hint(qmap, g), "template"
        cand = ai_gaps.get(did)
        if cand and cand.get("level") == g["level"]:
            if g["level"] >= 3 or not leaks(qmap, did, cand["hint"]):
                hint, src = cand["hint"].strip(), "ai"
        gaps.append({"dimension_id": did, "level": g["level"], "hint": hint, "source": src,
                     "trigger_words": trigger_words(qmap, did)})

    ai_right = (ai or {}).get("got_right", [])
    got_right = []
    for i, pid in enumerate(plan["got_right"]):
        p = pts[pid]
        label = qmap.dimensions[p["maps_to"]]["label"].split(" — ")[0]
        note = ai_right[i] if i < len(ai_right) else f"This covers a key part of the question: {label}."
        got_right.append({"point_id": pid, "text": p["text"], "note": note})

    ai_sharp = {s["point_id"]: s["question"] for s in (ai or {}).get("sharpen", [])}
    sharpen = [{"point_id": pid, "text": pts[pid]["text"],
                "question": ai_sharp.get(pid, "Add one concrete detail to this: a case, a provision, an example or a consequence that makes it specific.")}
               for pid in plan["sharpen"]]

    ai_fact = {f["point_id"]: f["note"] for f in (ai or {}).get("fact_checks", [])}
    fact_checks = [{"point_id": f["point_id"], "anchor": f["anchor"],
                    "note": ai_fact.get(f["point_id"], f"Check “{f['anchor']}” against the source before relying on it.")}
                   for f in plan["fact_flags"]]

    turn = (ai or {}).get("your_turn") or "Add to your brainstorm in whichever box needs it. About 90 seconds."
    if plan["star_top_n"] and str(plan["star_top_n"]) not in turn:
        turn += f" You have more points than fit in the answer: mark your top {plan['star_top_n']}."
    return ({"gate": plan["gate"], "decode_comment": comment, "got_right": got_right, "gaps": gaps, "sharpen": sharpen,
             "fact_checks": fact_checks, "star_top_n": plan["star_top_n"], "your_turn": turn,
             "source": "ai" if ai else "template"}, meta)


# ---- attempt 2: delta + reveal -------------------------------------------------------------

def build_delta(qmap: QuestionMap, analysis2: dict, hints_by_dim: dict[str, int]) -> list[dict]:
    """Classify each point the student ADDED in attempt 2."""
    items = []
    for p in analysis2["points"]:
        if not p["new_in_attempt2"] or p["duplicate_of"]:
            continue
        d = p.get("maps_to")
        if p["relevance"] != "relevant":
            kind = "not_relevant"
        elif p["parroted"]:
            kind = "parroted"
        elif d in hints_by_dim:
            kind = "hinted"
        elif d in qmap.dimensions:
            kind = "independent"
        elif d == "unmapped_relevant":
            kind = "independent_unmapped"
        else:
            kind = "other"
        items.append({"point_id": p["id"], "text": p["text"], "kind": kind,
                      "covers": qmap.dimensions[d]["label"] if d in qmap.dimensions else None})
    return items


def build_reveal(qmap: QuestionMap, sc2: dict) -> list[dict]:
    """Level-4: everything still missing (core, then strong), why the question's words should have led there,
    and the evidence — each fact marked verified/unverified so we never present an unchecked fact as settled."""
    out = []
    for tier in ("core", "strong"):
        for did in sc2["gaps"][tier]:
            d = qmap.dimensions[did]
            phrases = trigger_words(qmap, did)
            out.append({
                "dimension_id": did, "tier": tier, "label": d["label"], "trigger_words": phrases,
                "why": f"The question says {_quoted(phrases)}. Those words should have sent you looking for this.",
                "evidence": [{"text": e["text"], "verified": is_verified(e)} for e in d.get("evidence", [])],
            })
    return out
