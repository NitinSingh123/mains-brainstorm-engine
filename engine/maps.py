"""Question maps: the human-reviewed reference every attempt is scored against.

A map lives as YAML under knowledge/<topic>/answer-keys/. See
knowledge/federalism/answer-keys/gs2-fed-001-governor.yaml for the format.
"""
from __future__ import annotations

import glob
import os

import yaml

from . import sections as sec_mod
from . import text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KNOWLEDGE_DIR = os.environ.get("MAINS_KNOWLEDGE_DIR", os.path.join(ROOT, "knowledge"))
TIERS = ("core", "strong", "bonus")


class MapError(ValueError):
    pass


class QuestionMap:
    def __init__(self, raw: dict, path: str, raw_text: str):
        self.raw = raw
        self.path = path
        self.raw_text = raw_text  # sent verbatim (with comments) to the LLM as the reference
        try:
            self.id = str(raw["id"])
            self.question = " ".join(str(raw["question"]).split())
            self.dimensions = {d["id"]: d for d in raw["dimensions"]}
            self.dimension_order = [d["id"] for d in raw["dimensions"]]
            self.demands = {d["id"]: d for d in raw["decode"]["demands"]}
        except KeyError as e:
            raise MapError(f"{os.path.basename(path)}: missing required key {e}")
        self.paper = raw.get("paper", "")
        self.topic = raw.get("topic", "")
        self.source = raw.get("source", "")
        self.marks = raw.get("marks")
        self.word_limit = raw.get("word_limit")
        self.directives = raw["decode"].get("directives", [])
        self.anti_patterns = raw.get("anti_patterns", [])
        self.feasible = tuple(raw.get("feasible_point_range", [8, 12]))
        self.pyq_id = str(raw["pyq_id"]) if raw.get("pyq_id") else ""
        try:
            self.section_items = {s: sec_mod.items_for(raw, s) for s in sec_mod.CHECKED}
        except ValueError as e:
            raise MapError(f"{self.id}: {e}")
        self._validate()

    def _validate(self):
        name = self.id
        for did, d in self.dimensions.items():
            if d.get("tier") not in TIERS:
                raise MapError(f"{name}: dimension {did} has tier {d.get('tier')!r}; use core/strong/bonus")
            if d.get("demand") not in self.demands:
                raise MapError(f"{name}: dimension {did} points at unknown demand {d.get('demand')!r}")
            for k in ("label", "trigger"):
                if not d.get(k):
                    raise MapError(f"{name}: dimension {did} is missing '{k}'")
        if len(self.dimension_order) != len(self.dimensions):
            raise MapError(f"{name}: duplicate dimension ids")
        if not any(d["tier"] == "core" for d in self.dimensions.values()):
            raise MapError(f"{name}: a map needs at least one core dimension")

    # ---- helpers -------------------------------------------------------
    def tier_ids(self, tier: str) -> list[str]:
        return [i for i in self.dimension_order if self.dimensions[i]["tier"] == tier]

    def topic_path(self) -> list[str]:
        parts = (self.topic or "general").split(".")
        return [".".join(parts[: i + 1]) for i in range(len(parts))]

    def keywords(self, dim_id: str) -> set[str]:
        d = self.dimensions[dim_id]
        blob = " ".join([d["label"], d["trigger"]] + [e["text"] for e in d.get("evidence", [])])
        return set(text.tokens(blob))

    def anchor_terms(self, dim_id: str) -> set[str]:
        """Words/refs that would give the answer away if a hint used them (cases, article numbers)."""
        d = self.dimensions[dim_id]
        blob = " ".join(e["text"] for e in d.get("evidence", []))
        terms = set(text.proper_nouns(blob)) - set(text.tokens(self.question))
        terms |= {f"art {n}" for n in text.article_refs(blob)}
        return terms


def load_all() -> tuple[dict[str, QuestionMap], list[str]]:
    maps: dict[str, QuestionMap] = {}
    errors: list[str] = []
    pattern = os.path.join(KNOWLEDGE_DIR, "**", "answer-keys", "*.yaml")
    for path in sorted(glob.glob(pattern, recursive=True)):
        try:
            with open(path, encoding="utf-8") as f:
                raw_text = f.read()
            raw = yaml.safe_load(raw_text)
            qm = QuestionMap(raw, path, raw_text)
            if qm.id in maps:
                raise MapError(f"duplicate question id {qm.id}")
            maps[qm.id] = qm
        except (MapError, yaml.YAMLError, TypeError) as e:
            errors.append(f"{os.path.relpath(path, ROOT)}: {e}")
    return maps, errors


def is_verified(evidence_item: dict) -> bool:
    return bool(evidence_item.get("verified", False))
