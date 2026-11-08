"""Student profile: an append-only event log, with state DERIVED from it (docs/01 section 6).

Why derived: if a map is fixed or a rule changes, old attempts can be re-scored and the
profile rebuilt. A mutable "mastery number" cannot be debugged; an event log can.

Dimension ids are shared concept ids across maps: if two maps use `assent_to_bills`, practice on
either one updates the same node. Map authors should reuse an id when the concept is the same.
"""
from __future__ import annotations

import time

from . import sections as S
from .maps import QuestionMap

HALF_LIFE_DAYS = 30.0
INDEPENDENT_EVENTS = ("recalled_independent", "applied")
TIMED_SECS = 150  # default 'timed' limit; a session may pass its own target


def events_attempt1(qmap: QuestionMap, sc: dict, question_seen_before: bool, elapsed_secs: int,
                    limit: int = TIMED_SECS) -> list[dict]:
    """Independent first attempt. A gate-0 (misread) attempt is not evidence about recall: no events."""
    if sc["gate"] == 0:
        return []
    timed = 1 if elapsed_secs <= limit else 0
    evs = []
    for tier in ("core", "strong"):
        for did in qmap.tier_ids(tier):
            c = sc["covered"].get(did)
            if c is None:
                evs.append({"dimension_id": did, "event_type": "missed", "hint_level": None, "timed": timed, "detail": tier})
            elif c["best_quality"] in ("specific", "analytical"):  # a bare label is not demonstrated recall
                evs.append({"dimension_id": did, "event_type": "recalled_independent", "hint_level": None, "timed": timed, "detail": tier})
                if c["best_quality"] == "analytical" and not question_seen_before:
                    evs.append({"dimension_id": did, "event_type": "applied", "hint_level": None, "timed": timed, "detail": tier})
    return evs


def events_attempt2(qmap: QuestionMap, sc1: dict, delta: list[dict], hints_by_dim: dict[str, int],
                    analysis2: dict) -> list[dict]:
    """Newly covered dimensions after the hints. Hinted -> recalled_prompted(level). Not hinted -> independent.
    Parroted points earn nothing."""
    pts = {p["id"]: p for p in analysis2["points"]}
    evs, done = [], set()
    for item in delta:
        p = pts[item["point_id"]]
        did = p.get("maps_to")
        if did not in qmap.dimensions or did in sc1["covered"] or did in done or item["kind"] in ("parroted", "not_relevant"):
            continue
        tier = qmap.dimensions[did]["tier"]
        if tier == "bonus":
            continue
        done.add(did)
        if did in hints_by_dim:
            evs.append({"dimension_id": did, "event_type": "recalled_prompted", "hint_level": hints_by_dim[did],
                        "timed": 0, "detail": tier})
        else:
            evs.append({"dimension_id": did, "event_type": "recalled_independent", "hint_level": None,
                        "timed": 0, "detail": tier})
    return evs


def derive_states(events: list[dict], studied_seeds: set[str], now: float | None = None) -> dict[str, dict]:
    """{dimension_id: {state, independent, confidence, missed, prompted, self_report}}.
    state: no_evidence -> studied -> recalled -> applied.
    confidence = number of independent observations, each decayed by age (one lucky recall is not mastery)."""
    now = now or time.time()
    out: dict[str, dict] = {}
    for did in studied_seeds:
        out.setdefault(did, _blank())["seeded"] = True
    for e in events:
        s = out.setdefault(e["dimension_id"], _blank())
        t = e["event_type"]
        if t == "missed":
            s["missed"] += 1
        elif t == "recalled_prompted":
            s["prompted"] += 1
        elif t in INDEPENDENT_EVENTS:
            age_days = max(0.0, (now - e["created_at"]) / 86400.0)
            s["confidence"] += 0.5 ** (age_days / HALF_LIFE_DAYS)
            s["independent"] += 1
            if t == "applied":
                s["applied"] = True
        elif t == "self_report":
            s["self_report"] = e.get("detail")
    for s in out.values():
        studied = s.pop("seeded", False) or s["self_report"] in ("yes", "vaguely") or s["prompted"] > 0
        if s.pop("applied"):
            s["state"] = "applied"
        elif s["independent"] > 0:
            s["state"] = "recalled"
        elif studied:
            s["state"] = "studied"
        else:
            s["state"] = "no_evidence"
        s["confidence"] = round(s["confidence"], 2)
    return out


def _blank() -> dict:
    return {"state": "no_evidence", "independent": 0, "confidence": 0.0, "missed": 0, "prompted": 0,
            "self_report": None, "applied": False, "seeded": False}


def question_need(qmap: QuestionMap, states: dict[str, dict]) -> float:
    """How much would this question help this student? Higher = more due. Simple rules, not ML."""
    need = 0.0
    for tier, w in (("core", 2.0), ("strong", 1.0)):
        for did in qmap.tier_ids(tier):
            s = states.get(did)
            if s is None or s["state"] in ("no_evidence", "studied"):
                need += w * 1.0 + (0.5 * s["missed"] if s else 0)
            elif s["state"] == "recalled":
                need += w * 0.3
    return need


def events_sections(qmap: QuestionMap, analysis: dict) -> list[dict]:
    """Attempt-1 Intro/Conclusion checklist results as events (ids look like 'sec.intro.anchor'). An empty box
    counts as missed on every item: skipping the Intro or Conclusion is exactly the habit we want to see."""
    evs = []
    checks = analysis.get("section_checks", {})
    for sec in S.CHECKED:
        for it in qmap.section_items[sec]:
            met = (checks.get(sec, {}).get(it["id"]) or {}).get("met", False)
            evs.append({"dimension_id": S.event_id(sec, it["id"]), "event_type": "recalled_independent" if met else "missed",
                        "hint_level": None, "timed": None, "detail": it["tier"]})
    return evs


def events_sections_attempt2(qmap: QuestionMap, a1: dict, a2: dict) -> list[dict]:
    evs = []
    for sec in S.CHECKED:
        for it in qmap.section_items[sec]:
            m1 = (a1.get("section_checks", {}).get(sec, {}).get(it["id"]) or {}).get("met", False)
            m2 = (a2.get("section_checks", {}).get(sec, {}).get(it["id"]) or {}).get("met", False)
            if m2 and not m1:  # fixed after we named it: prompted, not independent
                evs.append({"dimension_id": S.event_id(sec, it["id"]), "event_type": "recalled_prompted", "hint_level": 1,
                            "timed": 0, "detail": it["tier"]})
    return evs


def writing_habits(events: list[dict]) -> list[dict]:
    """Intro/Conclusion habits across all sessions: for each checklist item, how often it was met on the first attempt."""
    agg: dict[str, dict] = {}
    for e in events:
        if not S.is_section_event(e["dimension_id"]):
            continue
        a = agg.setdefault(e["dimension_id"], {"missed": 0, "met": 0, "fixed_after_hint": 0, "recent": []})
        if e["event_type"] == "missed":
            a["missed"] += 1
            a["recent"].append(0)
        elif e["event_type"] == "recalled_independent":
            a["met"] += 1
            a["recent"].append(1)
        elif e["event_type"] == "recalled_prompted":
            a["fixed_after_hint"] += 1
    out = []
    for eid, a in agg.items():
        n = a["missed"] + a["met"]
        last = a["recent"][-3:]
        out.append({"id": eid, "label": S.event_label(eid), "missed": a["missed"], "met": a["met"], "attempts": n,
                    "fixed_after_hint": a["fixed_after_hint"], "recent": last,
                    "status": "habit" if a["missed"] >= 2 and a["missed"] / max(1, n) >= 0.5 else
                              "improving" if last and last[-1] == 1 and a["missed"] else "ok"})
    out.sort(key=lambda r: (-(r["status"] == "habit"), -r["missed"]))
    return out
