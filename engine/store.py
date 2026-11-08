"""SQLite storage. One file, created on first run, under students/ (git-ignored: student data never goes in git).

Tables mirror docs/02 section 6, simplified for a single-machine prototype. Every LLM call is logged with
tokens and latency from day one: that table IS the unit-economics dashboard.
"""
from __future__ import annotations

import json
import os
import sqlite3
import time
from contextlib import contextmanager

from .maps import ROOT

DB_PATH = os.environ.get("MAINS_DB", os.path.join(ROOT, "students", "app.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS notes (
  id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS topic_reports (
  user_id INTEGER NOT NULL, topic TEXT NOT NULL, level TEXT NOT NULL, created_at REAL NOT NULL,
  PRIMARY KEY (user_id, topic));
CREATE TABLE IF NOT EXISTS sessions (
  id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, question_id TEXT NOT NULL, mode TEXT NOT NULL,
  state TEXT NOT NULL, decode_text TEXT, attempt1_text TEXT, hints_json TEXT, revealed_json TEXT,
  started_at REAL NOT NULL, ended_at REAL);
CREATE TABLE IF NOT EXISTS attempts (
  id INTEGER PRIMARY KEY, session_id INTEGER NOT NULL, attempt_no INTEGER NOT NULL, raw_text TEXT NOT NULL,
  elapsed_secs INTEGER, analysis_json TEXT, scores_json TEXT, created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS evidence_events (
  id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, session_id INTEGER, question_id TEXT, dimension_id TEXT NOT NULL,
  event_type TEXT NOT NULL, hint_level INTEGER, timed INTEGER, detail TEXT, created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS llm_calls (
  id INTEGER PRIMARY KEY, session_id INTEGER, purpose TEXT, mode TEXT, model TEXT, prompt_version TEXT,
  tokens_in INTEGER, tokens_out INTEGER, tokens_cached INTEGER, latency_ms INTEGER, retries INTEGER, error TEXT,
  created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS user_pyqs (
  id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, year INTEGER, marks INTEGER, word_limit INTEGER,
  question TEXT NOT NULL, topic TEXT, created_at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS ev_user ON evidence_events(user_id, dimension_id);
"""


@contextmanager
def db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    try:
        yield con
        con.commit()
    finally:
        con.close()


def _now() -> float:
    return time.time()


def rows(cur) -> list[dict]:
    return [dict(r) for r in cur.fetchall()]


# ---- users, notes, topic self-reports ----
def get_or_create_user(name: str) -> dict:
    name = " ".join(name.split())[:60]
    with db() as c:
        r = c.execute("SELECT * FROM users WHERE name = ? COLLATE NOCASE", (name,)).fetchone()
        if r:
            return dict(r)
        cur = c.execute("INSERT INTO users(name, created_at) VALUES (?, ?)", (name, _now()))
        return {"id": cur.lastrowid, "name": name, "created_at": _now()}


def add_note(user_id: int, title: str, body: str) -> int:
    with db() as c:
        return c.execute("INSERT INTO notes(user_id, title, body, created_at) VALUES (?,?,?,?)",
                         (user_id, title.strip()[:120], body, _now())).lastrowid


def list_notes(user_id: int) -> list[dict]:
    with db() as c:
        return rows(c.execute("SELECT id, title, body, created_at FROM notes WHERE user_id = ? ORDER BY id DESC", (user_id,)))


def delete_note(user_id: int, note_id: int) -> None:
    with db() as c:
        c.execute("DELETE FROM notes WHERE id = ? AND user_id = ?", (note_id, user_id))


def set_topic_report(user_id: int, topic: str, level: str) -> None:
    with db() as c:
        c.execute("INSERT INTO topic_reports(user_id, topic, level, created_at) VALUES (?,?,?,?) "
                  "ON CONFLICT(user_id, topic) DO UPDATE SET level=excluded.level, created_at=excluded.created_at",
                  (user_id, topic, level, _now()))


def topic_reports(user_id: int) -> dict[str, str]:
    with db() as c:
        return {r["topic"]: r["level"] for r in c.execute("SELECT topic, level FROM topic_reports WHERE user_id = ?", (user_id,))}


# ---- sessions & attempts ----
def create_session(user_id: int, question_id: str, mode: str) -> int:
    with db() as c:
        return c.execute("INSERT INTO sessions(user_id, question_id, mode, state, started_at) VALUES (?,?,?,?,?)",
                         (user_id, question_id, mode, "decode", _now())).lastrowid


def get_session(session_id: int) -> dict | None:
    with db() as c:
        r = c.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        return dict(r) if r else None


def update_session(session_id: int, **fields) -> None:
    if not fields:
        return
    cols = ", ".join(f"{k} = ?" for k in fields)
    with db() as c:
        c.execute(f"UPDATE sessions SET {cols} WHERE id = ?", (*fields.values(), session_id))


def save_attempt(session_id: int, attempt_no: int, raw_text: str, elapsed: int, analysis: dict, scores: dict) -> int:
    with db() as c:
        return c.execute(
            "INSERT INTO attempts(session_id, attempt_no, raw_text, elapsed_secs, analysis_json, scores_json, created_at) "
            "VALUES (?,?,?,?,?,?,?)",
            (session_id, attempt_no, raw_text, elapsed, json.dumps(analysis), json.dumps(scores), _now())).lastrowid


def attempts_for(session_id: int) -> list[dict]:
    with db() as c:
        out = rows(c.execute("SELECT * FROM attempts WHERE session_id = ? ORDER BY attempt_no", (session_id,)))
    for a in out:
        a["analysis"] = json.loads(a.pop("analysis_json"))
        a["scores"] = json.loads(a.pop("scores_json"))
    return out


def question_seen_before(user_id: int, question_id: str, exclude_session: int) -> bool:
    with db() as c:
        r = c.execute("SELECT 1 FROM sessions WHERE user_id=? AND question_id=? AND id<>? AND state IN ('feedback','done') LIMIT 1",
                      (user_id, question_id, exclude_session)).fetchone()
        return r is not None


def history(user_id: int, limit: int = 30) -> list[dict]:
    with db() as c:
        sess = rows(c.execute("SELECT id, question_id, state, started_at FROM sessions WHERE user_id=? AND state IN ('feedback','done') "
                              "ORDER BY id DESC LIMIT ?", (user_id, limit)))
        for s in sess:
            s["attempts"] = []
            for a in c.execute("SELECT attempt_no, scores_json FROM attempts WHERE session_id=? ORDER BY attempt_no", (s["id"],)):
                sc = json.loads(a["scores_json"])
                s["attempts"].append({"attempt_no": a["attempt_no"], "gate": sc["gate"], "band": sc["band"],
                                      "composite": sc["composite"]})
        return sess


def revealed_dimensions(user_id: int) -> set[str]:
    """Dimension ids the student has legitimately SEEN: they hit them, or finished a session where they were revealed."""
    out: set[str] = set()
    with db() as c:
        for r in c.execute("SELECT revealed_json FROM sessions WHERE user_id=? AND revealed_json IS NOT NULL", (user_id,)):
            out |= set(json.loads(r["revealed_json"]))
    return out


# ---- evidence events ----
def add_events(user_id: int, session_id: int | None, question_id: str | None, events: list[dict]) -> None:
    if not events:
        return
    with db() as c:
        c.executemany(
            "INSERT INTO evidence_events(user_id, session_id, question_id, dimension_id, event_type, hint_level, timed, detail, created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            [(user_id, session_id, question_id, e["dimension_id"], e["event_type"], e.get("hint_level"), e.get("timed"),
              e.get("detail"), _now()) for e in events])


def events_for(user_id: int) -> list[dict]:
    with db() as c:
        return rows(c.execute("SELECT * FROM evidence_events WHERE user_id = ? ORDER BY id", (user_id,)))


def prior_misses(user_id: int, exclude_session: int) -> dict[str, int]:
    with db() as c:
        return {r["dimension_id"]: r["n"] for r in c.execute(
            "SELECT dimension_id, COUNT(*) n FROM evidence_events WHERE user_id=? AND event_type='missed' AND session_id<>? "
            "GROUP BY dimension_id", (user_id, exclude_session))}


# ---- llm usage ----
def log_llm_call(session_id: int | None, purpose: str, meta: dict) -> None:
    with db() as c:
        c.execute("INSERT INTO llm_calls(session_id, purpose, mode, model, prompt_version, tokens_in, tokens_out, tokens_cached, "
                  "latency_ms, retries, error, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                  (session_id, purpose, meta.get("mode"), meta.get("model"), meta.get("prompt_version"),
                   meta.get("tokens_in", 0), meta.get("tokens_out", 0), meta.get("tokens_cached", 0),
                   meta.get("latency_ms", 0), meta.get("retries", 0), meta.get("error"), _now()))


def usage_summary(user_id: int) -> dict:
    with db() as c:
        r = c.execute(
            "SELECT COUNT(*) calls, COALESCE(SUM(tokens_in),0) tin, COALESCE(SUM(tokens_out),0) tout, "
            "COALESCE(SUM(tokens_cached),0) tcached, COALESCE(AVG(NULLIF(latency_ms,0)),0) lat "
            "FROM llm_calls WHERE mode='live' AND session_id IN (SELECT id FROM sessions WHERE user_id=?)", (user_id,)).fetchone()
        return {"live_calls": r["calls"], "tokens_in": r["tin"], "tokens_out": r["tout"], "tokens_cached": r["tcached"],
                "avg_latency_ms": int(r["lat"])}


def section_history(user_id: int, exclude_session: int) -> dict[str, dict]:
    """{'sec.intro.anchor': {'missed': n, 'met': n}} from earlier sessions' attempt-1 checks."""
    out: dict[str, dict] = {}
    with db() as c:
        for r in c.execute(
                "SELECT dimension_id, event_type, COUNT(*) n FROM evidence_events WHERE user_id=? AND dimension_id LIKE 'sec.%' "
                "AND session_id<>? AND event_type IN ('missed','recalled_independent') GROUP BY dimension_id, event_type",
                (user_id, exclude_session)):
            d = out.setdefault(r["dimension_id"], {"missed": 0, "met": 0})
            d["missed" if r["event_type"] == "missed" else "met"] += r["n"]
    return out


# ---- PYQs the student pasted or uploaded ----
def add_user_pyqs(user_id: int, items: list[dict]) -> int:
    with db() as c:
        have = {" ".join(r["question"].lower().split()) for r in c.execute("SELECT question FROM user_pyqs WHERE user_id=?", (user_id,))}
        n = 0
        for it in items:
            key = " ".join(it["question"].lower().split())
            if key in have:
                continue
            have.add(key)
            c.execute("INSERT INTO user_pyqs(user_id, year, marks, word_limit, question, topic, created_at) VALUES (?,?,?,?,?,?,?)",
                      (user_id, it.get("year") or 0, it.get("marks"), it.get("word_limit"), it["question"], it.get("topic"), _now()))
            n += 1
        return n


def list_user_pyqs(user_id: int) -> list[dict]:
    with db() as c:
        return rows(c.execute("SELECT * FROM user_pyqs WHERE user_id=? ORDER BY year DESC, id", (user_id,)))


def delete_user_pyqs(user_id: int, pyq_id: int | None = None) -> None:
    with db() as c:
        if pyq_id is None:
            c.execute("DELETE FROM user_pyqs WHERE user_id=?", (user_id,))
        else:
            c.execute("DELETE FROM user_pyqs WHERE user_id=? AND id=?", (user_id, pyq_id))
