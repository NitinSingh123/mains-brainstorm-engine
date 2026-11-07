import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.pop("ANTHROPIC_API_KEY", None)  # tests always run in demo mode
_TMP = tempfile.mkdtemp()
os.environ["MAINS_DB"] = os.path.join(_TMP, "test.db")

from engine import feedback, maps, notes, profile, store  # noqa: E402
from engine.service import Service, ServiceError  # noqa: E402

BRAINSTORM = open(os.path.join(ROOT, "golden", "gs2-fed-001", "attempt-01.txt"), encoding="utf-8").read()
DECODE = "Discuss Gov const position + examine issues"


class LoopTests(unittest.TestCase):
    def setUp(self):
        if os.path.exists(store.DB_PATH):
            os.remove(store.DB_PATH)
        self.svc = Service()
        self.user = self.svc.login("Tester")

    def run_session(self, added="Floor test after hung assembly, Governor invites single largest party"):
        s = self.svc.start(self.user["id"], "gs2-fed-001")
        r1 = self.svc.attempt1(s["session_id"], DECODE, BRAINSTORM, 100)
        r2 = self.svc.attempt2(s["session_id"], added, 50)
        return s, r1, r2

    def test_full_loop(self):
        s, r1, r2 = self.run_session()
        self.assertTrue(r1["can_continue"])
        self.assertLessEqual(len(r1["feedback"]["gaps"]), 3)
        self.assertEqual(r1["feedback"]["gaps"][0]["level"], 1)
        self.assertIn("after", r2)
        self.assertTrue(any(d["kind"] in ("hinted", "independent") for d in r2["delta"]))

    def test_dimension_ids_never_reach_the_client_in_attempt1(self):
        s = self.svc.start(self.user["id"], "gs2-fed-001")
        r1 = self.svc.attempt1(s["session_id"], DECODE, BRAINSTORM, 90)
        blob = json.dumps(r1)
        self.assertNotIn("govt_formation", blob)
        self.assertNotIn("dimension_id", blob)

    def test_hints_do_not_leak_answers(self):
        s = self.svc.start(self.user["id"], "gs2-fed-001")
        r1 = self.svc.attempt1(s["session_id"], DECODE, BRAINSTORM, 90)
        hints = " ".join(g["hint"] for g in r1["feedback"]["gaps"]).lower()
        for word in ("bommai", "rameshwar", "subhash desai", "floor test"):
            self.assertNotIn(word, hints)

    def test_level_escalates_after_repeated_misses(self):
        for _ in range(2):
            self.run_session(added="")
        s = self.svc.start(self.user["id"], "gs2-fed-001")
        r1 = self.svc.attempt1(s["session_id"], DECODE, BRAINSTORM, 90)
        self.assertEqual(r1["feedback"]["gaps"][0]["level"], 2)

    def test_reveal_has_unverified_marker_and_profile_is_spoiler_safe(self):
        before = self.svc.profile(self.user["id"])
        self.assertEqual(before["dimensions"], [])
        s, r1, r2 = self.run_session(added="")
        self.assertTrue(r2["reveal"])
        self.assertTrue(all(e["verified"] is False for g in r2["reveal"] for e in g["evidence"]))
        prof = self.svc.profile(self.user["id"])
        self.assertGreater(len(prof["dimensions"]), 0)
        self.assertEqual(prof["sessions_done"], 1)

    def test_misread_gate_blocks_continuation_and_records_nothing(self):
        s = self.svc.start(self.user["id"], "gs2-fed-001")
        r1 = self.svc.attempt1(s["session_id"], "mangoes and rivers", BRAINSTORM, 90)
        self.assertEqual(r1["gate"], 0)
        self.assertFalse(r1["can_continue"])
        self.assertEqual(store.events_for(self.user["id"]), [])
        with self.assertRaises(ServiceError):
            self.svc.attempt2(s["session_id"], "x", 10)

    def test_cannot_submit_attempt1_twice_or_skip_to_attempt2(self):
        s = self.svc.start(self.user["id"], "gs2-fed-001")
        with self.assertRaises(ServiceError):
            self.svc.attempt2(s["session_id"], "x", 5)
        self.svc.attempt1(s["session_id"], DECODE, BRAINSTORM, 90)
        with self.assertRaises(ServiceError):
            self.svc.attempt1(s["session_id"], DECODE, BRAINSTORM, 90)

    def test_empty_and_bad_input_rejected(self):
        s = self.svc.start(self.user["id"], "gs2-fed-001")
        with self.assertRaises(ServiceError):
            self.svc.attempt1(s["session_id"], DECODE, "  ", 5)
        with self.assertRaises(ServiceError):
            self.svc.start(self.user["id"], "no-such-question")
        with self.assertRaises(ServiceError):
            self.svc.login("x")

    def test_notes_seed_studied_and_hint_points_to_note_without_quoting(self):
        body = "# Governor and floor tests\nWhen no party has a majority the Governor decides who to invite and the floor test settles it.\n" \
               "# Other\nUnrelated stuff about fisheries."
        self.svc.add_note(self.user["id"], "Polity notes", body)
        k = self.svc.knowledge(self.user["id"])
        self.assertEqual(k["notes"][0]["title"], "Polity notes")
        qm = self.svc.maps["gs2-fed-001"]
        ref = notes.find_ref(qm, "govt_formation", store.list_notes(self.user["id"]))
        self.assertIsNotNone(ref)
        self.assertEqual(ref["heading"], "Governor and floor tests")
        # level-3 template hint points at the note, never quotes its body
        hint = feedback.template_hint(qm, {"dimension_id": "govt_formation", "level": 3, "note_ref": ref})
        self.assertIn("Polity notes", hint)
        self.assertNotIn("invite", hint)

    def test_topic_self_report_marks_concepts_studied(self):
        self.svc.set_topic(self.user["id"], "federalism", "well")
        k = self.svc.knowledge(self.user["id"])
        top = [t for t in k["topics"] if t["path"] == "federalism"]
        self.assertTrue(top)
        self.assertGreater(top[0]["counts"]["studied"], 0)
        with self.assertRaises(ServiceError):
            self.svc.set_topic(self.user["id"], "astrology", "well")

    def test_llm_usage_is_logged(self):
        self.run_session()
        with store.db() as c:
            n = c.execute("SELECT COUNT(*) FROM llm_calls").fetchone()[0]
        self.assertGreaterEqual(n, 3)


class ProfileLogicTests(unittest.TestCase):
    def test_prompted_recall_is_not_independent_mastery(self):
        ev = [{"dimension_id": "d", "event_type": "recalled_prompted", "created_at": 1.0, "hint_level": 1}]
        st = profile.derive_states(ev, set(), now=2.0)["d"]
        self.assertEqual(st["state"], "studied")
        self.assertEqual(st["independent"], 0)

    def test_independent_recall_decays(self):
        now = 100 * 86400.0
        fresh = profile.derive_states([{"dimension_id": "d", "event_type": "recalled_independent", "created_at": now}], set(), now)["d"]
        old = profile.derive_states([{"dimension_id": "d", "event_type": "recalled_independent", "created_at": 0.0}], set(), now)["d"]
        self.assertGreater(fresh["confidence"], old["confidence"])
        self.assertEqual(fresh["state"], "recalled")


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from app.server import make_handler
        from http.server import ThreadingHTTPServer
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(Service()))
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def req(self, path, body=None):
        url = f"http://127.0.0.1:{self.port}{path}"
        data = None if body is None else json.dumps(body).encode()
        r = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"} if data else {})
        try:
            with urllib.request.urlopen(r) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_static_and_status(self):
        code, body = self.req("/")
        self.assertEqual(code, 200)
        self.assertIn(b"Mains Brainstorm", body)
        code, body = self.req("/api/status")
        self.assertEqual(json.loads(body)["live"], False)

    def test_path_traversal_blocked(self):
        code, _ = self.req("/../engine/service.py")
        self.assertEqual(code, 404)
        code, _ = self.req("/%2e%2e/engine/service.py")
        self.assertEqual(code, 404)

    def test_bad_requests_get_clean_errors(self):
        code, body = self.req("/api/attempt1", {"session_id": 999, "text": "x"})
        self.assertEqual(code, 404)
        code, body = self.req("/api/start", {})
        self.assertEqual(code, 400)

    def test_loop_over_http(self):
        _, u = self.req("/api/login", {"name": "HttpUser"})
        uid = json.loads(u)["id"]
        _, s = self.req("/api/start", {"user_id": uid, "question_id": "gs2-fed-001"})
        sid = json.loads(s)["session_id"]
        code, r1 = self.req("/api/attempt1", {"session_id": sid, "decode_text": DECODE, "text": BRAINSTORM, "elapsed": 100})
        self.assertEqual(code, 200)
        code, r2 = self.req("/api/attempt2", {"session_id": sid, "added_text": "floor test hung assembly", "elapsed": 40})
        self.assertEqual(code, 200)
        self.assertIn("reveal", json.loads(r2))


if __name__ == "__main__":
    unittest.main()
