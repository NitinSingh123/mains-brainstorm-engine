"""The practice loop, framework-free: knowledge inputs -> pick question -> attempt 1 -> feedback ->
attempt 2 -> delta + reveal -> profile update.  app/server.py only turns HTTP into calls to this class.
"""
from __future__ import annotations

import json
import time

import base64
import binascii

from . import analyse as analyse_mod
from . import boxes as boxes_mod
from . import docs, feedback, llm, maps, notes as notes_mod, profile, score, store, syllabus
from . import sections as sec_mod

DEFAULT_TARGET_SECS = 180   # soft target for the whole brainstorm; the clock never stops you
TARGET_BY_MARKS = {10: 150, 15: 180, 20: 210}
MAX_CHARS = 3000            # per box
MAX_NOTE_CHARS = 200_000
MAX_UPLOAD_BYTES = 6_000_000


class ServiceError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def _clip(s, limit=MAX_CHARS) -> str:
    return (s or "").strip()[:limit]


def _secs(v, cap=3600) -> int:
    try:
        return max(0, min(int(v or 0), cap))
    except (TypeError, ValueError):
        return 0


def _boxes_in(v) -> dict[str, str]:
    """Accept {intro, body, conclusion} (new) or a plain string (old clients: everything is the Body)."""
    if isinstance(v, str):
        v = {"body": v}
    if not isinstance(v, dict):
        v = {}
    return boxes_mod.clip_sections(v, MAX_CHARS)


def _timing(v) -> dict:
    v = v if isinstance(v, dict) else {}
    return {k: _secs(v.get(k)) for k in ("total", *sec_mod.SECTIONS)}


def target_for(qm) -> int:
    return TARGET_BY_MARKS.get(qm.marks, DEFAULT_TARGET_SECS)


def _public_review(review: dict) -> dict:
    """The review as the client may see it: body gaps already hide dimension ids (they were stripped upstream)."""
    body = dict(review["body"])
    body["gaps"] = [{"level": g["level"], "hint": g["hint"], "source": g["source"], "trigger_words": g["trigger_words"]}
                    for g in body.get("gaps", [])]
    return {**review, "body": body}


class Service:
    def __init__(self):
        self.maps, self.map_errors = maps.load_all()

    # ---------- basics ----------
    def status(self) -> dict:
        live = llm.is_live()
        return {"live": live, "model": llm.model_name() if live else "demo-keyword-matcher",
                "questions": len(self.maps), "map_errors": self.map_errors}

    def login(self, name: str) -> dict:
        name = (name or "").strip()
        if len(name) < 2:
            raise ServiceError("Enter a name (2+ characters).")
        return store.get_or_create_user(name)

    def _qmap(self, qid: str) -> maps.QuestionMap:
        if qid not in self.maps:
            raise ServiceError("Unknown question.", 404)
        return self.maps[qid]

    def _session(self, session_id, user_id=None) -> dict:
        s = store.get_session(int(session_id or 0))
        if not s:
            raise ServiceError("Session not found.", 404)
        return s

    # ---------- student knowledge ----------
    def _seeds(self, user_id: int) -> set[str]:
        """Dimensions the student has given us a reason to call 'studied': in their notes, or their topic self-report."""
        notes = store.list_notes(user_id)
        seeds = {d for (_q, d) in notes_mod.studied_dimensions(self.maps, notes)}
        reports = store.topic_reports(user_id)
        for qm in self.maps.values():
            if any(reports.get(t) in ("vaguely", "well") for t in qm.topic_path()):
                seeds |= set(qm.dimension_order)
        return seeds

    def _states(self, user_id: int) -> dict[str, dict]:
        return profile.derive_states(store.events_for(user_id), self._seeds(user_id))

    def knowledge(self, user_id: int) -> dict:
        notes = store.list_notes(user_id)
        reports = store.topic_reports(user_id)
        states = self._states(user_id)

        # topic tree, built from the maps' dotted topic paths
        nodes: dict[str, dict] = {}
        for qm in self.maps.values():
            for path in qm.topic_path():
                n = nodes.setdefault(path, {"path": path, "name": path.split(".")[-1].replace("_", " "),
                                            "depth": path.count("."), "concepts": set(), "questions": set()})
                n["concepts"] |= {d for d in qm.dimension_order if qm.dimensions[d]["tier"] != "bonus"}
                n["questions"].add(qm.id)
        topics = []
        for path in sorted(nodes):
            n = nodes[path]
            counts = {"no_evidence": 0, "studied": 0, "recalled": 0, "applied": 0}
            for d in n["concepts"]:
                counts[states.get(d, {"state": "no_evidence"})["state"]] += 1
            topics.append({"path": path, "name": n["name"], "depth": n["depth"], "level": reports.get(path),
                           "questions": len(n["questions"]), "concepts": len(n["concepts"]), "counts": counts})

        # which note covers how many concepts (counts only: never reveal what the concepts are)
        per_note = {n["id"]: 0 for n in notes}
        for qm in self.maps.values():
            for d in qm.dimension_order:
                ref = notes_mod.find_ref(qm, d, notes)
                if ref:
                    per_note[ref["note_id"]] = per_note.get(ref["note_id"], 0) + 1
        out_notes = [{"id": n["id"], "title": n["title"], "preview": n["body"][:140],
                      "chars": len(n["body"]), "matches_concepts": per_note.get(n["id"], 0)} for n in notes]
        return {"topics": topics, "notes": out_notes}

    def add_note(self, user_id: int, title: str, body: str) -> None:
        title, body = _clip(title, 120), _clip(body, MAX_NOTE_CHARS)
        if not title or len(body) < 20:
            raise ServiceError("A note needs a title and at least a few lines of text.")
        store.add_note(user_id, title, body)

    def add_note_file(self, user_id: int, filename: str, data_b64: str, title: str = "") -> dict:
        try:
            data = base64.b64decode(data_b64 or "", validate=False)
        except (binascii.Error, ValueError):
            raise ServiceError("The file couldn't be read.")
        if not data:
            raise ServiceError("That file is empty.")
        if len(data) > MAX_UPLOAD_BYTES:
            raise ServiceError("That file is over 6 MB. Split it or paste the text.", 413)
        try:
            body = docs.extract(filename, data)
        except docs.DocError as e:
            raise ServiceError(str(e))
        body = body.strip()
        if len(body) < 20:
            raise ServiceError("Found almost no text in that file.")
        title = _clip(title, 120) or (filename or "Uploaded notes").rsplit(".", 1)[0][:120]
        store.add_note(user_id, title, body[:MAX_NOTE_CHARS])
        return {"title": title, "chars": min(len(body), MAX_NOTE_CHARS), "truncated": len(body) > MAX_NOTE_CHARS}

    # ---------- syllabus, PYQs, coverage ----------
    def add_pyqs(self, user_id: int, raw: str) -> dict:
        items = syllabus.parse_pyq_text(_clip(raw, 400_000))
        if not items:
            raise ServiceError("Found no questions. Use one per line, e.g.  2019 | 15 | Discuss ...  (year and marks are optional).")
        return {"added": store.add_user_pyqs(user_id, items), "found": len(items)}

    def delete_pyqs(self, user_id: int, pyq_id=None) -> None:
        store.delete_user_pyqs(user_id, int(pyq_id) if pyq_id else None)

    def coverage(self, user_id: int) -> dict:
        sessions: dict[str, int] = {}
        for h in store.history(user_id, 500):
            if h["state"] == "done":
                sessions[h["question_id"]] = sessions.get(h["question_id"], 0) + 1
        notes = store.list_notes(user_id)
        pyqs = store.list_user_pyqs(user_id)
        return {"clusters": [syllabus.coverage(c, notes, pyqs, self.maps, sessions) if "_error" not in c
                             else {"cluster": c["_cluster"], "error": c["_error"]} for c in syllabus.load_syllabi()]}

    def set_topic(self, user_id: int, topic: str, level: str) -> None:
        if level not in ("no", "vaguely", "well"):
            raise ServiceError("Level must be no / vaguely / well.")
        if not any(topic in qm.topic_path() for qm in self.maps.values()):
            raise ServiceError("Unknown topic.")
        store.set_topic_report(user_id, topic, level)

    # ---------- choosing a question ----------
    def questions(self, user_id: int) -> list[dict]:
        states = self._states(user_id)
        done = {h["question_id"] for h in store.history(user_id, limit=500)}
        rows = []
        for qm in self.maps.values():
            rows.append({"id": qm.id, "paper": qm.paper, "topic": qm.topic, "marks": qm.marks, "word_limit": qm.word_limit,
                         "question": qm.question, "source": qm.source, "seen": qm.id in done,
                         "need": profile.question_need(qm, states)})
        # unseen questions first, then by how much this student needs them
        rows.sort(key=lambda r: (r["seen"], -r["need"]))
        for i, r in enumerate(rows):
            r["suggested"] = i == 0
            r.pop("need")
        return rows

    # ---------- the loop ----------
    def start(self, user_id: int, question_id: str) -> dict:
        qm = self._qmap(question_id)
        sid = store.create_session(user_id, qm.id, "deep")
        return {"session_id": sid, "question": {"id": qm.id, "text": qm.question, "marks": qm.marks,
                                                "word_limit": qm.word_limit, "paper": qm.paper},
                "target_secs": target_for(qm), "boxes": [{"id": x, "label": sec_mod.LABELS[x]} for x in sec_mod.SECTIONS]}

    def attempt1(self, session_id: int, decode_text: str, sections, elapsed: int, timing=None) -> dict:
        s = self._session(session_id)
        if s["state"] != "decode":
            raise ServiceError("This session already has a first attempt.")
        qm, uid = self._qmap(s["question_id"]), s["user_id"]
        decode_text, first = _clip(decode_text, 400), _boxes_in(sections)
        if sum(len(v) for v in first.values()) < 3:
            raise ServiceError("Write something first. Even a few keywords.")
        timing = _timing(timing)
        elapsed = _secs(elapsed) or timing["total"]
        timing["total"] = timing["total"] or elapsed
        target = target_for(qm)
        composed = boxes_mod.compose(first)

        try:
            analysis, meta = analyse_mod.analyse(qm, decode_text, composed)
        except analyse_mod.AnalysisFailed as e:
            store.log_llm_call(session_id, "analyse", {"mode": "live" if llm.is_live() else "demo", "error": str(e)})
            raise ServiceError(f"Couldn't evaluate this attempt ({e}). Nothing was recorded. Try again.", 502)
        store.log_llm_call(session_id, "analyse", meta)
        analysis["timing"] = timing

        sc = score.score_analysis(qm, analysis)
        plan = feedback.plan_feedback(qm, analysis, sc, store.prior_misses(uid, session_id), store.list_notes(uid))
        fb, fmeta = feedback.build_feedback(qm, analysis, plan)
        store.log_llm_call(session_id, "feedback", fmeta)
        review = boxes_mod.build_review(qm, analysis, sc, fb, store.section_history(uid, session_id), timing, target)

        seen = store.question_seen_before(uid, qm.id, session_id)
        store.save_attempt(session_id, 1, composed, elapsed, analysis, sc)
        if sc["gate"] > 0:
            store.add_events(uid, session_id, qm.id, profile.events_attempt1(qm, sc, seen, elapsed, target)
                             + profile.events_sections(qm, analysis))

        hints_by_dim = {g["dimension_id"]: g["level"] for g in fb["gaps"]}
        store.update_session(session_id, decode_text=decode_text,
                             attempt1_text=json.dumps({"sections": first, "timing": timing}, ensure_ascii=False),
                             hints_json=json.dumps({"by_dim": hints_by_dim, "shown": [g["hint"] for g in fb["gaps"]]}),
                             state="feedback" if sc["gate"] > 0 else "misread")
        return {
            "gate": sc["gate"],
            "feedback": {
                "decode_comment": fb["decode_comment"],
                "got_right": fb["got_right"],
                "gaps": [{"level": g["level"], "hint": g["hint"], "source": g["source"], "trigger_words": g["trigger_words"]}
                         for g in fb["gaps"]],  # dimension ids stay server-side: they would give the answer away
                "sharpen": fb["sharpen"], "fact_checks": fb["fact_checks"], "your_turn": fb["your_turn"],
                "star_top_n": fb["star_top_n"], "source": fb["source"]},
            "review": _public_review(review),
            "points_written": sc["counts"]["active"],
            "can_continue": sc["gate"] > 0,
        }

    def attempt2(self, session_id: int, added, elapsed: int, timing=None) -> dict:
        s = self._session(session_id)
        if s["state"] != "feedback":
            raise ServiceError("Attempt 2 is only available right after feedback on attempt 1.")
        qm, uid = self._qmap(s["question_id"]), s["user_id"]
        added = _boxes_in(added) if not isinstance(added, str) else _boxes_in({"body": added})
        elapsed = _secs(elapsed)
        try:
            saved = json.loads(s["attempt1_text"] or "{}")
            first = saved["sections"]
        except (ValueError, KeyError, TypeError):  # a session saved by an older version
            first = {"intro": "", "body": s["attempt1_text"] or "", "conclusion": ""}
        a1 = store.attempts_for(session_id)[0]
        sc1, hints = a1["scores"], json.loads(s["hints_json"] or "{}")
        hints_by_dim, hints_shown = hints.get("by_dim", {}), hints.get("shown", [])

        if any(added.values()):
            full = boxes_mod.compose(first, added)
            try:
                analysis2, meta = analyse_mod.analyse(qm, s["decode_text"] or "", full, hints_shown)
            except analyse_mod.AnalysisFailed as e:
                store.log_llm_call(session_id, "analyse2", {"mode": "live" if llm.is_live() else "demo", "error": str(e)})
                raise ServiceError(f"Couldn't evaluate attempt 2 ({e}). Nothing was recorded. Try again.", 502)
            store.log_llm_call(session_id, "analyse2", meta)
        else:  # nothing added: no need to pay for a second analysis
            analysis2 = a1["analysis"]
            full = boxes_mod.compose(first)
        sc2 = score.score_analysis(qm, analysis2)

        delta = feedback.build_delta(qm, analysis2, hints_by_dim)
        store.save_attempt(session_id, 2, full, elapsed, analysis2, sc2)
        store.add_events(uid, session_id, qm.id, profile.events_attempt2(qm, sc1, delta, hints_by_dim, analysis2)
                         + profile.events_sections_attempt2(qm, a1["analysis"], analysis2))

        reveal = feedback.build_reveal(qm, sc2)
        seen_dims = [d for d in qm.dimension_order if qm.dimensions[d]["tier"] != "bonus" or d in sc2["covered"]]
        store.update_session(session_id, state="done", ended_at=time.time(), revealed_json=json.dumps(seen_dims))
        for d in delta:
            d["section"] = next((p["section"] for p in analysis2["points"] if p["id"] == d["point_id"]), "body")

        return {
            "before": {"band": sc1["band"], "scores": sc1["scores"]},
            "after": {"band": sc2["band"], "scores": sc2["scores"], "details": sc2["details"]},
            "names": score.NAMES,
            "delta": delta,
            "boxes": boxes_mod.box_delta(qm, a1["analysis"], analysis2),
            "reveal": reveal,
            "fact_flags": sc2["fact_flags"],
            "gaps_remaining": len(reveal),
            "self_report": [{"dimension_id": r["dimension_id"], "label": r["label"]} for r in reveal],
        }

    def self_report(self, session_id: int, answers: dict) -> None:
        s = self._session(session_id)
        qm = self._qmap(s["question_id"])
        evs = []
        for did, val in (answers or {}).items():
            if did in qm.dimensions and val in ("yes", "vaguely", "no"):
                evs.append({"dimension_id": did, "event_type": "self_report", "hint_level": None, "timed": None, "detail": val})
        store.add_events(s["user_id"], session_id, qm.id, evs)

    # ---------- profile ----------
    def profile(self, user_id: int) -> dict:
        states = self._states(user_id)
        revealed = store.revealed_dimensions(user_id)
        info = {}
        for qm in self.maps.values():
            for d in qm.dimension_order:
                info.setdefault(d, {"label": qm.dimensions[d]["label"], "tier": qm.dimensions[d]["tier"], "topic": qm.topic})
        dims = []
        for d in sorted(revealed):
            if d in info:
                st = states.get(d, {"state": "no_evidence", "independent": 0, "confidence": 0.0, "missed": 0, "prompted": 0})
                dims.append({"dimension_id": d, **info[d], **{k: st[k] for k in ("state", "independent", "confidence", "missed", "prompted")}})
        order = {"no_evidence": 0, "studied": 1, "recalled": 2, "applied": 3}
        dims.sort(key=lambda r: (order[r["state"]], -r["missed"]))
        return {"dimensions": dims, "habits": profile.writing_habits(store.events_for(user_id)),
                "history": store.history(user_id), "usage": store.usage_summary(user_id),
                "sessions_done": len(store.history(user_id, 500))}
