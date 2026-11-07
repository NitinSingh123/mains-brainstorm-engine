"""Deterministic scoring. The LLM labels points; this code turns labels into numbers.

Same labels in -> same scores out, every time. Thresholds are first-draft values from
docs/01-brainstorm-evaluator-v1.md section 2 and are meant to be recalibrated on real data.
"""
from __future__ import annotations

from .maps import QuestionMap

WEIGHTS = {"A": 3, "B": 3, "C": 2, "D": 2, "E": 1, "F": 1}
MAX_COMPOSITE = 3 * sum(WEIGHTS.values())  # 36
TIER_WEIGHT = {"core": 2, "strong": 1}
QUALITY_RANK = {"label": 0, "specific": 1, "analytical": 2}
NAMES = {
    "A": "Demand coverage",
    "B": "Dimensional coverage",
    "C": "Specificity",
    "D": "Evidence",
    "E": "Focus",
    "F": "Prioritisation & structure",
}
# Placeholder band cut-offs on the 0-1 composite. Not calibrated.
BANDS = [(0.80, "Strong"), (0.60, "Solid"), (0.35, "Developing"), (0.0, "Needs work")]


def _bucket(value: float, t3: float, t2: float, t1: float) -> int:
    if value >= t3:
        return 3
    if value >= t2:
        return 2
    if value >= t1:
        return 1
    return 0


def band(ratio: float) -> str:
    for cut, name in BANDS:
        if ratio >= cut:
            return name
    return BANDS[-1][1]


def active_points(analysis: dict) -> list[dict]:
    return [p for p in analysis["points"] if not p.get("duplicate_of")]


def coverage(qmap: QuestionMap, analysis: dict) -> dict[str, dict]:
    """dimension id -> {'best_quality': ..., 'point_ids': [...]} for dimensions with >=1 relevant point."""
    cov: dict[str, dict] = {}
    for p in active_points(analysis):
        d = p.get("maps_to")
        if p["relevance"] == "relevant" and d in qmap.dimensions:
            c = cov.setdefault(d, {"best_quality": "label", "point_ids": []})
            c["point_ids"].append(p["id"])
            if QUALITY_RANK[p["quality"]] > QUALITY_RANK[c["best_quality"]]:
                c["best_quality"] = p["quality"]
    return cov


def gate(decode_check: dict) -> int:
    if decode_check.get("misread"):
        return 0
    if decode_check.get("missed_directives") or decode_check.get("drifts"):
        return 1
    return 2


def score_analysis(qmap: QuestionMap, analysis: dict) -> dict:
    pts = active_points(analysis)
    relevant = [p for p in pts if p["relevance"] == "relevant"]
    cov = coverage(qmap, analysis)
    dims = qmap.dimensions

    # A — demand coverage
    covered_demands = {dims[d]["demand"] for d in cov}
    explicit = [i for i, dm in qmap.demands.items() if dm.get("explicit")]
    implicit = [i for i in qmap.demands if i not in explicit]
    miss_exp = [i for i in explicit if i not in covered_demands]
    miss_imp = [i for i in implicit if i not in covered_demands]
    if not miss_exp and not miss_imp:
        a = 3
    elif not miss_exp:
        a = 2
    elif len(miss_exp) == 1 and len(explicit) > 1:
        a = 1
    else:
        a = 0
    a_detail = f"{len(covered_demands)} of {len(qmap.demands)} demands covered" + (
        f" (missing: {', '.join(qmap.demands[i]['text'] for i in miss_exp + miss_imp)})" if miss_exp + miss_imp else ""
    )

    # B — dimensional coverage, tier-weighted, saturating (one point covers a dimension)
    num = den = 0
    for did, d in dims.items():
        w = TIER_WEIGHT.get(d["tier"], 0)
        den += w
        if did in cov:
            num += w
    b_ratio = num / den if den else 0.0
    b = _bucket(b_ratio, 0.85, 0.60, 0.35)
    core_ids, strong_ids = qmap.tier_ids("core"), qmap.tier_ids("strong")
    b_detail = (
        f"core {sum(1 for i in core_ids if i in cov)}/{len(core_ids)}, "
        f"strong {sum(1 for i in strong_ids if i in cov)}/{len(strong_ids)} ({b_ratio:.0%} weighted)"
    )

    # C — specificity
    specific = [p for p in relevant if QUALITY_RANK[p["quality"]] >= 1]
    c_ratio = len(specific) / len(relevant) if relevant else 0.0
    c = _bucket(c_ratio, 0.70, 0.45, 0.20)
    c_detail = f"{len(specific)} of {len(relevant)} relevant points are specific or analytical ({c_ratio:.0%})"

    # D — evidence. Accurate anchors on relevant points, minus one level per inaccurate anchor.
    accurate = {e["anchor"].strip().lower() for p in relevant for e in p["evidence"] if e["status"] == "accurate"}
    wrong = [(p["id"], e["anchor"]) for p in pts for e in p["evidence"] if e["status"] == "inaccurate"]
    d_raw = 3 if len(accurate) >= 4 else 2 if len(accurate) >= 2 else 1 if len(accurate) == 1 else 0
    d = max(0, d_raw - len(wrong))
    d_detail = f"{len(accurate)} accurate anchor(s), {len(wrong)} inaccurate"

    # E — focus (precision after removing repetition)
    e_ratio = len(relevant) / len(pts) if pts else 0.0
    e = _bucket(e_ratio, 0.90, 0.75, 0.55)
    e_detail = f"{len(relevant)} of {len(pts)} non-repeated points are relevant ({e_ratio:.0%})"

    # F — structure
    st = analysis["structure"]
    intent = st["has_intro_seed"] or st["has_conclusion_seed"] or st["top_marked"]
    if st["grouped"] and st["ordered"] and st["top_marked"]:
        f = 3
    elif st["grouped"] or st["ordered"]:
        f = 2
    elif intent:
        f = 1
    else:
        f = 0
    f_detail = ", ".join(
        n for n, on in [("grouped", st["grouped"]), ("ordered", st["ordered"]), ("top points marked", st["top_marked"]),
                        ("intro seed", st["has_intro_seed"]), ("conclusion seed", st["has_conclusion_seed"])] if on
    ) or "flat list"

    scores = {"A": a, "B": b, "C": c, "D": d, "E": e, "F": f}
    details = {"A": a_detail, "B": b_detail, "C": c_detail, "D": d_detail, "E": e_detail, "F": f_detail}
    composite = sum(scores[k] * WEIGHTS[k] for k in scores) / MAX_COMPOSITE

    # Gaps are judged only against the reviewed map: core first, then strong. Bonus is never a gap.
    gaps = {t: [i for i in qmap.tier_ids(t) if i not in cov] for t in ("core", "strong")}

    # 'label'-quality points on relevant ideas are the best sharpening targets: core dimensions first.
    def _prio(p):
        tier = dims[p["maps_to"]]["tier"] if p.get("maps_to") in dims else "zzz"
        return {"core": 0, "strong": 1, "bonus": 2}.get(tier, 3)

    label_points = sorted([p for p in relevant if p["quality"] == "label"], key=_prio)

    n_active = len(pts)
    return {
        "gate": gate(analysis["decode_check"]),
        "scores": scores,
        "details": details,
        "names": NAMES,
        "composite": round(composite, 4),
        "band": band(composite),
        "covered": cov,
        "gaps": gaps,
        "label_point_ids": [p["id"] for p in label_points],
        "fact_flags": [{"point_id": pid, "anchor": anchor} for pid, anchor in wrong],
        "counts": {"points": len(analysis["points"]), "active": n_active, "relevant": len(relevant)},
        "star_top_n": qmap.feasible[1] if n_active > qmap.feasible[1] else None,
    }
