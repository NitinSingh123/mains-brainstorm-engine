import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import maps, schema, score  # noqa: E402


def load_golden():
    path = os.path.join(ROOT, "golden", "gs2-fed-001", "attempt-01.labels.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class MapTests(unittest.TestCase):
    def test_sample_map_loads(self):
        all_maps, errors = maps.load_all()
        self.assertEqual(errors, [])
        self.assertIn("gs2-fed-001", all_maps)
        qm = all_maps["gs2-fed-001"]
        self.assertEqual(len(qm.tier_ids("core")), 5)
        self.assertEqual(len(qm.tier_ids("strong")), 5)

    def test_bad_map_is_rejected(self):
        raw = {"id": "x", "question": "q", "decode": {"demands": [{"id": "D1", "text": "t", "explicit": True}]},
               "dimensions": [{"id": "d", "demand": "NOPE", "tier": "core", "label": "l", "trigger": "t"}]}
        with self.assertRaises(maps.MapError):
            maps.QuestionMap(raw, "x.yaml", "")


class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.qm = maps.load_all()[0]["gs2-fed-001"]
        self.g = load_golden()
        self.analysis = {k: self.g[k] for k in ("decode_check", "points", "structure")}

    def test_golden_labels_are_schema_valid(self):
        self.assertEqual(schema.validate_analysis(self.analysis, self.qm), [])

    def test_reproduces_worked_example(self):
        schema.normalize_analysis(self.analysis)
        s = score.score_analysis(self.qm, self.analysis)
        exp = self.g["expected"]
        self.assertEqual(s["gate"], exp["gate"])
        self.assertEqual(s["scores"], exp["scores"])
        self.assertAlmostEqual(s["composite"], exp["composite"], places=3)
        self.assertEqual(s["gaps"]["core"], exp["gaps_core"])
        # B detail from docs/01: core 4/5, strong 3/5 -> 0.73
        self.assertIn("core 4/5", s["details"]["B"])
        self.assertIn("strong 3/5", s["details"]["B"])

    def test_scoring_is_deterministic(self):
        schema.normalize_analysis(self.analysis)
        self.assertEqual(score.score_analysis(self.qm, self.analysis), score.score_analysis(self.qm, self.analysis))

    def test_repetition_does_not_inflate_coverage(self):
        schema.normalize_analysis(self.analysis)
        before = score.score_analysis(self.qm, self.analysis)
        extra = {"id": "p11", "text": "agent of centre again", "maps_to": "dual_role", "relevance": "relevant",
                 "quality": "label", "evidence": [], "duplicate_of": "p4"}
        self.analysis["points"].append(extra)
        after = score.score_analysis(self.qm, self.analysis)
        self.assertEqual(before["scores"], after["scores"])

    def test_bonus_dimension_never_becomes_a_gap(self):
        schema.normalize_analysis(self.analysis)
        s = score.score_analysis(self.qm, self.analysis)
        self.assertNotIn("everyday_friction", s["gaps"]["core"] + s["gaps"]["strong"])

    def test_misread_question_gates_to_zero(self):
        self.analysis["decode_check"]["misread"] = True
        schema.normalize_analysis(self.analysis)
        self.assertEqual(score.score_analysis(self.qm, self.analysis)["gate"], 0)

    def test_inaccurate_fact_is_flagged_and_deducts(self):
        self.analysis["points"][0]["evidence"].append({"anchor": "Art 999", "status": "inaccurate"})
        schema.normalize_analysis(self.analysis)
        s = score.score_analysis(self.qm, self.analysis)
        self.assertEqual(s["scores"]["D"], 2)
        self.assertEqual(s["fact_flags"], [{"point_id": "p1", "anchor": "Art 999"}])

    def test_flooding_with_points_triggers_star_request(self):
        schema.normalize_analysis(self.analysis)
        for i in range(11, 16):
            self.analysis["points"].append({"id": f"p{i}", "text": f"filler {i}", "maps_to": None, "relevance": "irrelevant",
                                            "quality": "label", "evidence": [], "duplicate_of": None})
        s = score.score_analysis(self.qm, self.analysis)
        self.assertEqual(s["star_top_n"], self.qm.feasible[1])


class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.qm = maps.load_all()[0]["gs2-fed-001"]

    def test_rejects_unknown_dimension_and_bad_enums(self):
        bad = {"decode_check": {"misread": False, "drifts": False, "missed_directives": []},
               "points": [{"id": "p1", "text": "x", "maps_to": "made_up_dim", "relevance": "maybe", "quality": "label"}],
               "structure": {"grouped": False, "ordered": False, "top_marked": False,
                             "has_intro_seed": False, "has_conclusion_seed": False}}
        errs = schema.validate_analysis(bad, self.qm)
        self.assertTrue(any("maps_to" in e for e in errs))
        self.assertTrue(any("relevance" in e for e in errs))

    def test_rejects_non_object(self):
        self.assertTrue(schema.validate_analysis([], self.qm))


if __name__ == "__main__":
    unittest.main()
