"""ANALYSE step: brainstorm text -> labelled atomic points (LLM call #1, or demo labeller).

Every output is validated against the schema. Invalid output is retried once with the
validation errors appended; a second failure raises AnalysisFailed — we never fabricate a result.
"""
from __future__ import annotations

import hashlib
import json
import os

from . import boxes, demo, llm, schema
from .maps import ROOT, QuestionMap

PROMPT_DIR = os.path.join(ROOT, "prompts")
MARK = demo.MARK


class AnalysisFailed(RuntimeError):
    pass


def read_prompt(name: str) -> str:
    with open(os.path.join(PROMPT_DIR, name), encoding="utf-8") as f:
        return f.read()


def prompt_version(name: str = "analyse.md") -> str:
    return hashlib.sha1(read_prompt(name).encode("utf-8")).hexdigest()[:8]


def analyse(qmap: QuestionMap, decode_text: str, text: str, hints_shown: list[str] | None = None) -> tuple[dict, dict]:
    """Returns (analysis, meta). `text` may contain the attempt-2 marker line."""
    hints_shown = hints_shown or []
    if not llm.is_live():
        analysis = demo.demo_analyse(qmap, decode_text, text)
        errs = schema.validate_analysis(analysis, qmap, require_checks=True)
        if errs:  # a bug in the demo labeller, not a user problem
            raise AnalysisFailed("demo labeller produced invalid output: " + "; ".join(errs[:3]))
        analysis = boxes.finalize(qmap, schema.normalize_analysis(analysis), text, trust_sections=True)
        return analysis, {
            "mode": "demo", "model": "demo-keyword-matcher", "tokens_in": 0, "tokens_out": 0, "tokens_cached": 0,
            "latency_ms": 0, "retries": 0, "prompt_version": "demo"}

    system = read_prompt("analyse.md")
    map_block = {"type": "text", "text": f"<question_map>\n{qmap.raw_text}\n</question_map>",
                 "cache_control": {"type": "ephemeral"}}  # map first so repeat attempts reuse the cached prefix
    hints_txt = "\n".join(f"- {h}" for h in hints_shown) if hints_shown else "none"
    expect = {sec: [{"id": i["id"], "met_only_if": i["judge"]} for i in qmap.section_items[sec]] for sec in ("intro", "conclusion")}
    task = (f"<section_expectations>\n{json.dumps(expect, ensure_ascii=False, indent=1)}\n</section_expectations>\n\n"
            f"<student_decode>\n{decode_text.strip() or '(empty)'}\n</student_decode>\n\n"
            f"<student_brainstorm>\n{text.strip()}\n</student_brainstorm>\n\n"
            f"<hints_given_before_this_attempt>\n{hints_txt}\n</hints_given_before_this_attempt>\n\n"
            "Return the JSON object now.")
    blocks = [map_block, {"type": "text", "text": task}]

    meta = {"mode": "live", "model": llm.model_name(), "tokens_in": 0, "tokens_out": 0, "tokens_cached": 0,
            "latency_ms": 0, "retries": 0, "prompt_version": prompt_version()}
    last_errors: list[str] = []
    for attempt in range(2):
        use = blocks if attempt == 0 else blocks + [{"type": "text", "text":
            "Your previous reply was invalid: " + "; ".join(last_errors[:6]) +
            ". Return ONLY the corrected JSON object."}]
        try:
            r = llm.call(system, use, max_tokens=4000, temperature=0.0)
        except llm.LLMError as e:
            raise AnalysisFailed(str(e))
        for k in ("tokens_in", "tokens_out", "tokens_cached", "latency_ms"):
            meta[k] += r[k]
        meta["model"] = r["model"]
        try:
            obj = llm.extract_json(r["text"])
        except ValueError as e:
            last_errors = [f"not valid JSON ({e})"]
            meta["retries"] += 1
            continue
        errs = schema.validate_analysis(obj, qmap, require_checks=True)
        if not errs:
            return boxes.finalize(qmap, schema.normalize_analysis(obj), text), meta
        last_errors = errs
        meta["retries"] += 1
    raise AnalysisFailed("the model's reply did not match the required format twice: " + "; ".join(last_errors[:3]))
