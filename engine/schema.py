"""Strict validation of LLM output. We never trust the model's JSON: a bad shape is retried
once, then reported as a failure — never turned into a made-up result."""
from __future__ import annotations

from . import sections as S
from .maps import QuestionMap

RELEVANCE = {"relevant", "tangential", "irrelevant"}
QUALITY = {"label", "specific", "analytical"}
STATUS = {"accurate", "inaccurate", "unverifiable"}


def _is_str(x) -> bool:
    return isinstance(x, str) and x.strip() != ""


def validate_analysis(obj, qmap: QuestionMap, require_checks: bool = False) -> list[str]:
    errs: list[str] = []
    if not isinstance(obj, dict):
        return ["top level must be a JSON object"]

    dc = obj.get("decode_check")
    if not isinstance(dc, dict):
        errs.append("decode_check must be an object")
    else:
        for k in ("misread", "drifts"):
            if not isinstance(dc.get(k), bool):
                errs.append(f"decode_check.{k} must be true/false")
        if not isinstance(dc.get("missed_directives"), list):
            errs.append("decode_check.missed_directives must be a list")

    pts = obj.get("points")
    if not isinstance(pts, list):
        errs.append("points must be a list")
        pts = []
    seen: set[str] = set()
    for i, p in enumerate(pts):
        where = f"points[{i}]"
        if not isinstance(p, dict):
            errs.append(f"{where} must be an object")
            continue
        pid = p.get("id")
        if not _is_str(pid):
            errs.append(f"{where}.id missing")
        elif pid in seen:
            errs.append(f"{where}.id {pid!r} is duplicated")
        else:
            seen.add(pid)
        if not _is_str(p.get("text")):
            errs.append(f"{where}.text missing")
        if p.get("section") is not None and p.get("section") not in S.SECTIONS:
            errs.append(f"{where}.section must be one of {list(S.SECTIONS)}")
        m = p.get("maps_to")
        if m is not None and m != "unmapped_relevant" and m not in qmap.dimensions:
            errs.append(f"{where}.maps_to {m!r} is not a dimension id of this map, 'unmapped_relevant' or null")
        if p.get("relevance") not in RELEVANCE:
            errs.append(f"{where}.relevance must be one of {sorted(RELEVANCE)}")
        if p.get("quality") not in QUALITY:
            errs.append(f"{where}.quality must be one of {sorted(QUALITY)}")
        ev = p.get("evidence", [])
        if not isinstance(ev, list):
            errs.append(f"{where}.evidence must be a list")
        else:
            for j, e in enumerate(ev):
                if not (isinstance(e, dict) and _is_str(e.get("anchor")) and e.get("status") in STATUS):
                    errs.append(f"{where}.evidence[{j}] needs anchor + status in {sorted(STATUS)}")
    for i, p in enumerate(pts):
        if isinstance(p, dict) and p.get("duplicate_of") not in (None, "") and p.get("duplicate_of") not in seen:
            errs.append(f"points[{i}].duplicate_of refers to an unknown point id")

    st = obj.get("structure")
    if not isinstance(st, dict):
        errs.append("structure must be an object")
    else:
        for k in ("grouped", "ordered", "top_marked", "has_intro_seed", "has_conclusion_seed"):
            if not isinstance(st.get(k), bool):
                errs.append(f"structure.{k} must be true/false")
    sc = obj.get("section_checks")
    if sc is None and not require_checks:
        pass
    elif not isinstance(sc, dict):
        errs.append("section_checks must be an object with 'intro' and 'conclusion'")
    else:
        for sec in S.CHECKED:
            box = sc.get(sec)
            want = [i["id"] for i in qmap.section_items[sec]]
            if not isinstance(box, dict):
                errs.append(f"section_checks.{sec} must be an object keyed by {want}")
                continue
            for iid in want:
                c = box.get(iid)
                if not (isinstance(c, dict) and isinstance(c.get("met"), bool)):
                    errs.append(f"section_checks.{sec}.{iid} must be {{\"met\": true/false, \"quote\": \"...\"}}")
                elif c["met"] and not _is_str(c.get("quote")):
                    errs.append(f"section_checks.{sec}.{iid} is met but has no quote copied from that box")
    return errs


def normalize_analysis(obj: dict) -> dict:
    """Fill optional fields with defaults (call only after validate_analysis passes)."""
    for p in obj["points"]:
        p.setdefault("evidence", [])
        p["duplicate_of"] = p.get("duplicate_of") or None
        p["parroted"] = bool(p.get("parroted", False))
        p["new_in_attempt2"] = bool(p.get("new_in_attempt2", False))
        p["section"] = p["section"] if p.get("section") in S.SECTIONS else "body"
    obj["decode_check"].setdefault("comment", "")
    obj.setdefault("section_checks", {})
    return obj


def validate_feedback(obj, gap_ids: list[str], point_ids: set[str]) -> list[str]:
    errs: list[str] = []
    if not isinstance(obj, dict):
        return ["top level must be a JSON object"]
    gr = obj.get("got_right", [])
    if not isinstance(gr, list) or not all(_is_str(x) for x in gr) or len(gr) > 3:
        errs.append("got_right must be a list of at most 3 non-empty strings")
    gaps = obj.get("gaps", [])
    if not isinstance(gaps, list) or len(gaps) > 3:
        errs.append("gaps must be a list of at most 3 items")
        gaps = []
    for i, g in enumerate(gaps):
        if not isinstance(g, dict) or g.get("dimension_id") not in gap_ids:
            errs.append(f"gaps[{i}].dimension_id must be one of the dimensions you were given: {gap_ids}")
            continue
        if g.get("level") not in (1, 2, 3):
            errs.append(f"gaps[{i}].level must be 1, 2 or 3")
        if not _is_str(g.get("hint")) or len(g["hint"]) > 400:
            errs.append(f"gaps[{i}].hint must be a non-empty string under 400 characters")
    sh = obj.get("sharpen", [])
    if not isinstance(sh, list) or len(sh) > 2:
        errs.append("sharpen must be a list of at most 2 items")
        sh = []
    for i, s in enumerate(sh):
        if not isinstance(s, dict) or s.get("point_id") not in point_ids or not _is_str(s.get("question")):
            errs.append(f"sharpen[{i}] needs a known point_id and a question")
    fc = obj.get("fact_checks", [])
    if not isinstance(fc, list):
        errs.append("fact_checks must be a list")
    else:
        for i, f in enumerate(fc):
            if not isinstance(f, dict) or f.get("point_id") not in point_ids or not _is_str(f.get("note")):
                errs.append(f"fact_checks[{i}] needs a known point_id and a note")
    if not _is_str(obj.get("your_turn", "x")):
        errs.append("your_turn must be a non-empty string")
    return errs
