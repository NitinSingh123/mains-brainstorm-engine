"""Intro / Body / Conclusion: what each box is expected to contain.

The Intro and Conclusion expectations are generic exam-answer skills, not question content, so naming
them to the student is not a spoiler. (Body content is different: it is judged against the question's
map, and body gaps are hinted through the question's own trigger words.)

A question map may override the defaults with `intro_expectations` / `conclusion_expectations`.
"""
from __future__ import annotations

SECTIONS = ("intro", "body", "conclusion")
LABELS = {"intro": "Intro", "body": "Body", "conclusion": "Conclusion"}
TIERS = ("core", "strong", "bonus")
CHECKED = ("intro", "conclusion")  # the boxes judged by a checklist; the body is judged against the map

DEFAULT_ITEMS = {
    "intro": [
        {"id": "frames_question", "shape": '"<Term> means ... ; in this question it matters because ..." (one line, your own words).', "tier": "core", "label": "Frames the question",
         "judge": "met only if the intro defines the central term or issue of the question, or sets its context, in the "
                  "student's own words. A bare heading or a list of facts is not framing.",
         "missing": "Your intro doesn't frame the question yet: there is no definition or context for the central term or issue.",
         "how": "Open with one line that defines the central term or sets the context, in your own words, before any fact."},
        {"id": "anchor", "shape": 'One line carrying a checkable anchor: "<Article / report / case / figure> + what it shows".', "tier": "strong", "label": "Opens with a concrete anchor",
         "judge": "met only if the intro contains at least one concrete, checkable anchor: a named provision or Article, a "
                  "committee or report, a case, a data point, or a dated recent event.",
         "missing": "Your intro has no concrete anchor (a provision, report, case, data point or recent event).",
         "how": "Add one specific, checkable anchor early: an Article, a committee or report, a figure, or a recent event."},
    ],
    "conclusion": [
        {"id": "way_forward", "shape": '"Reform 1: ... ; Reform 2: ..." — two concrete, doable steps.', "tier": "core", "label": "Way forward",
         "judge": "met only if the conclusion proposes at least one concrete step, reform or direction. 'Reforms needed' "
                  "or 'way forward' written with nothing concrete after it is NOT met.",
         "missing": "Your conclusion has no concrete way forward: nothing says what should actually change or be done.",
         "how": "Name one or two concrete steps or reforms, not just the words 'way forward'."},
        {"id": "balanced", "shape": '"While <the good side>, <the cost or the other view>; hence <resolution>."', "tier": "strong", "label": "Balanced closing",
         "judge": "met only if the conclusion acknowledges more than one side or a trade-off, or otherwise avoids ending "
                  "on a one-sided verdict.",
         "missing": "Your conclusion ends one-sided: it doesn't acknowledge a competing view or a trade-off.",
         "how": "Add a clause that grants the other side or names the trade-off before you close."},
        {"id": "links_back", "shape": "Re-use the question's own key phrase in your last line.", "tier": "strong", "label": "Links back to the question",
         "judge": "met only if the conclusion ties back to the specific theme or ask of THIS question rather than ending "
                  "on a generic line that would fit any question on the topic.",
         "missing": "Your conclusion doesn't link back to what this particular question asked.",
         "how": "Reuse the question's own key phrase in your last line so the answer visibly closes the loop."},
        {"id": "value_add", "shape": '"... in keeping with <constitutional value / vision / SDG>."', "tier": "bonus", "label": "Adds a broader frame",
         "judge": "met only if the conclusion adds a broader frame: a constitutional value, a committee's vision, an SDG, "
                  "or an ethical or philosophical angle.",
         "missing": "Your conclusion adds no broader frame.",
         "how": "Close with a constitutional value, a vision document, an SDG or an ethical angle."},
    ],
}


def event_id(section: str, item_id: str) -> str:
    return f"sec.{section}.{item_id}"


def is_section_event(dim_id: str) -> bool:
    return str(dim_id).startswith("sec.")


_EVENT_LABELS = {event_id(s, i["id"]): f"{LABELS[s]}: {i['label']}" for s, items in DEFAULT_ITEMS.items() for i in items}


def event_label(eid: str) -> str:
    if eid in _EVENT_LABELS:
        return _EVENT_LABELS[eid]
    parts = eid.split(".", 2)
    if len(parts) == 3 and parts[1] in LABELS:
        return f"{LABELS[parts[1]]}: {parts[2].replace('_', ' ')}"
    return eid


def items_for(raw: dict, section: str) -> list[dict]:
    """The checklist for a section: the map's own list if it has one, else the defaults."""
    override = raw.get(f"{section}_expectations")
    if override is None:
        return [dict(i) for i in DEFAULT_ITEMS[section]]
    if not isinstance(override, list) or not override:
        raise ValueError(f"{section}_expectations must be a non-empty list")
    seen, out = set(), []
    for it in override:
        if not isinstance(it, dict):
            raise ValueError(f"{section}_expectations entries must be objects")
        for k in ("id", "label", "missing", "how"):
            if not it.get(k):
                raise ValueError(f"{section}_expectations item is missing '{k}'")
        if it.get("tier") not in TIERS:
            raise ValueError(f"{section}_expectations item {it['id']} needs tier core/strong/bonus")
        if it["id"] in seen:
            raise ValueError(f"{section}_expectations has duplicate id {it['id']}")
        seen.add(it["id"])
        item = dict(it)
        item.setdefault("judge", item["label"])
        item.setdefault("shape", "")
        out.append(item)
    return out
