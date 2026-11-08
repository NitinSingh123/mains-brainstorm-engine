"""Syllabus, PYQ bank and notes coverage for a topic cluster such as Governance.

All of this is plain word matching (no AI, no cost). It tells you WHERE to look; it cannot judge whether
your notes are good. Topic keywords live in knowledge/<cluster>/syllabus.yaml and are ours, not UPSC's.
"""
from __future__ import annotations

import csv
import glob
import os
import re
from collections import Counter

import yaml

from . import notes as notes_mod
from . import text as T
from .maps import KNOWLEDGE_DIR, ROOT

DIRECTIVES = ["discuss", "examine", "critically", "analyse", "analyze", "evaluate", "comment", "elucidate", "explain",
              "assess", "highlight", "justify", "substantiate", "elaborate", "illustrate", "compare", "bring out", "suggest"]
# words common to nearly every UPSC question: never a useful "missing topic"
GENERIC = set("india indian government governance state states system policy public question answer role issues issue "
              "major ways various different recent measures steps important context respect light view basis "
              "discuss examine critically analyse evaluate comment explain assess highlight justify elaborate suggest "
              "whether there been being should would could does under between among their these those such "
              "such-as effective effectiveness challenge challenges need needs improve making make made development".split())


def _norm(s: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", (s or "").lower()))


def load_syllabi() -> list[dict]:
    out = []
    for path in sorted(glob.glob(os.path.join(KNOWLEDGE_DIR, "*", "syllabus.yaml"))):
        try:
            with open(path, encoding="utf-8") as f:
                raw = yaml.safe_load(f)
            raw["_dir"] = os.path.dirname(path)
            raw["_cluster"] = raw.get("cluster") or os.path.basename(os.path.dirname(path))
            for t in raw["topics"]:
                t["id"], t["name"], t["keywords"]
            out.append(raw)
        except (OSError, yaml.YAMLError, KeyError, TypeError) as e:
            out.append({"_error": f"{os.path.relpath(path, ROOT)}: {e}", "_cluster": os.path.basename(os.path.dirname(path)), "topics": []})
    return out


def load_pyqs(cluster_dir: str, cluster: str) -> list[dict]:
    path = os.path.join(cluster_dir, "pyqs.csv")
    rows = []
    if not os.path.isfile(path):
        return rows
    with open(path, encoding="utf-8-sig", newline="") as f:
        for i, r in enumerate(csv.DictReader(f), start=1):
            q = (r.get("question") or "").strip()
            if not q:
                continue
            rows.append({"id": (r.get("id") or "").strip() or f"pyq-{cluster}-{r.get('year') or 0}-{i}",
                         "year": _int(r.get("year")), "marks": _int(r.get("marks")), "word_limit": _int(r.get("word_limit")),
                         "paper": (r.get("paper") or "GS2").strip(), "question": q,
                         "topic": (r.get("topic") or "").strip(), "source": "repo"})
    return rows


def _int(v):
    try:
        return int(str(v).strip())
    except (ValueError, TypeError):
        return None


def parse_pyq_text(raw: str) -> list[dict]:
    """Accepts a CSV with a header (year,marks,word_limit,question,...), or lines like
    '2019 | 15 | Question text', '2019 | Question text', or just 'Question text'."""
    raw = (raw or "").strip()
    if not raw:
        return []
    lines = [l for l in raw.splitlines() if l.strip()]
    out = []
    if "question" in lines[0].lower() and "," in lines[0]:
        for r in csv.DictReader(lines):
            q = (r.get("question") or "").strip()
            if q:
                out.append({"year": _int(r.get("year")), "marks": _int(r.get("marks")), "word_limit": _int(r.get("word_limit")),
                            "question": q[:1500], "topic": (r.get("topic") or "").strip() or None})
        return out
    for l in lines:
        parts = [p.strip() for p in re.split(r"\s*[|\t]\s*", l.strip())]
        year = marks = None
        if len(parts) >= 3 and re.fullmatch(r"(19|20)\d{2}", parts[0]) and re.fullmatch(r"\d{1,2}", parts[1]):
            year, marks, q = int(parts[0]), int(parts[1]), " | ".join(parts[2:])
        elif len(parts) >= 2 and re.fullmatch(r"(19|20)\d{2}", parts[0]):
            year, q = int(parts[0]), " | ".join(parts[1:])
        else:
            q = l.strip()
        q = re.sub(r"^\s*\d+[.)]\s+", "", q)
        if len(q) >= 15:
            out.append({"year": year, "marks": marks, "word_limit": None, "question": q[:1500], "topic": None})
    return out


def _kw_hit(kw: str, text_l: str) -> bool:
    kw = kw.lower()
    pat = r"\b" + re.escape(kw) + (r"(?:s|es)?\b" if len(kw) <= 4 else "")
    return re.search(pat, text_l) is not None


def tag_topic(question: str, topics: list[dict]) -> str | None:
    t = question.lower()
    best, best_score = None, 0
    for tp in topics:
        score = sum(2 if " " in k else 1 for k in tp["keywords"] if _kw_hit(k, t))
        if score > best_score:
            best, best_score = tp["id"], score
    return best


def _display_words(questions: list[str]) -> dict[str, str]:
    disp: dict[str, str] = {}
    for q in questions:
        for w in T.tokens(q, 5):
            disp.setdefault(T.stem(w), w)
    return disp


def _frequent_terms(questions: list[str], min_df: int = 2) -> list[tuple[str, int]]:
    df: Counter = Counter()
    for q in questions:
        for st in {T.stem(w) for w in T.tokens(q, 5) if w not in GENERIC}:
            df[st] += 1
    disp = _display_words(questions)
    return [(disp[s], n) for s, n in df.most_common(40) if n >= min_df]


def coverage(cluster: dict, user_notes: list[dict], user_pyqs: list[dict], maps: dict, sessions_by_q: dict[str, int]) -> dict:
    topics = cluster["topics"]
    pyqs = load_pyqs(cluster["_dir"], cluster["_cluster"]) + [
        {"id": f"u{u['id']}", "uid": u["id"], "year": u["year"] or None, "marks": u["marks"], "word_limit": u["word_limit"],
         "paper": "GS2", "question": u["question"], "topic": u["topic"] or "", "source": "yours"} for u in user_pyqs]
    by_norm = {_norm(m.question): m for m in maps.values()}
    by_pyq_id = {m.pyq_id: m for m in maps.values() if m.pyq_id}
    valid = {t["id"] for t in topics}
    for p in pyqs:
        p["topic"] = p["topic"] if p["topic"] in valid else (tag_topic(p["question"], topics) or "")
        m = by_pyq_id.get(p["id"]) or by_norm.get(_norm(p["question"]))
        p["map_id"] = m.id if m else None

    notes_text = [(n, notes_mod.sections(n)) for n in user_notes]
    all_notes_blob = " ".join(n["title"] + " " + n["body"] for n in user_notes).lower()
    notes_stems = T.stems(all_notes_blob)

    out_topics = []
    for tp in topics:
        mine = [p for p in pyqs if p["topic"] == tp["id"]]
        hits = [k for k in tp["keywords"] if _kw_hit(k, all_notes_blob)]
        sec_hits = 0
        for _n, secs in notes_text:
            for head, body in secs:
                blob = (head + " " + body).lower()
                if sum(1 for k in tp["keywords"] if _kw_hit(k, blob)) >= 2:
                    sec_hits += 1
        status = "none" if not hits else "thin" if len(hits) < 4 else "covered"
        missing = [w for w, _n in _frequent_terms([p["question"] for p in mine]) if T.stem(w) not in notes_stems][:8]
        practised = sum(sessions_by_q.get(p["map_id"], 0) for p in mine if p["map_id"])
        out_topics.append({
            "id": tp["id"], "name": tp["name"], "line": tp.get("line", ""),
            "pyq_count": len(mine), "years": sorted({p["year"] for p in mine if p["year"]}),
            "mapped": sum(1 for p in mine if p["map_id"]), "practised": practised,
            "notes": {"status": status, "keywords_found": hits[:10], "sections": sec_hits},
            "missing_terms": missing,
            "questions": [{"id": p["id"], "uid": p.get("uid"), "year": p["year"], "marks": p["marks"], "text": p["question"],
                           "map_id": p["map_id"], "source": p["source"]} for p in sorted(mine, key=lambda x: -(x["year"] or 0))],
        })
    untagged = [{"id": p["id"], "uid": p.get("uid"), "year": p["year"], "text": p["question"], "map_id": p["map_id"]}
                for p in pyqs if not p["topic"]]
    dcount: Counter = Counter()
    for p in pyqs:
        ql = p["question"].lower()
        for d in DIRECTIVES:
            if re.search(r"\b" + d, ql):
                dcount["analyse" if d == "analyze" else d] += 1
    overall_missing = [w for w, _n in _frequent_terms([p["question"] for p in pyqs], 3) if T.stem(w) not in notes_stems][:12]
    return {"cluster": cluster["_cluster"], "exam": cluster.get("exam", ""), "paper": cluster.get("paper", ""),
            "pyq_total": len(pyqs), "pyq_with_map": sum(1 for p in pyqs if p["map_id"]), "notes_count": len(user_notes),
            "topics": out_topics, "untagged": untagged, "directives": dict(dcount.most_common(8)),
            "overall_missing_terms": overall_missing}
