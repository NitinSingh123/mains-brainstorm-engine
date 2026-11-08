import base64
import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.pop("ANTHROPIC_API_KEY", None)
_TMP = tempfile.mkdtemp()
os.environ["MAINS_DB"] = os.path.join(_TMP, "boxes.db")

from engine import analyse, boxes, demo, docs, llm, profile, schema, store, syllabus  # noqa: E402
from engine.service import Service, ServiceError  # noqa: E402

DECODE = "Discuss Governor position and examine contentious issues"
INTRO = "Governor is the constitutional head of a state under Art 153, appointed by the President."
BODY = "Art 163 discretion\nHung assembly - who to invite\nArt 356 report\nPolitisation of appointments"
CONC = "Reforms needed"
GOOD_CONC = "Centre should follow Sarkaria and Punchhi guidelines on appointment; however, state autonomy must be balanced with national unity, in the spirit of cooperative federalism and the Governor's constitutional position."


def sections(i=INTRO, b=BODY, c=CONC):
    return {"intro": i, "body": b, "conclusion": c}


class BoxTests(unittest.TestCase):
    def setUp(self):
        if os.path.exists(store.DB_PATH):
            os.remove(store.DB_PATH)
        self.svc = Service()
        self.user = self.svc.login("Tester")
        self.qm = self.svc.maps["gs2-fed-001"]

    def go(self, sec, timing=None, added=None, elapsed=170):
        s = self.svc.start(self.user["id"], "gs2-fed-001")
        r1 = self.svc.attempt1(s["session_id"], DECODE, sec, elapsed, timing or {"total": elapsed, "intro": 20, "body": 140, "conclusion": 10})
        r2 = self.svc.attempt2(s["session_id"], added if added is not None else {}, 40) if r1["can_continue"] else None
        return s, r1, r2

    def test_compose_parse_roundtrip_and_marker(self):
        c = boxes.compose(sections(), {"body": "extra point"})
        p = boxes.parse(c)
        self.assertEqual(p["intro"], INTRO)
        self.assertIn(boxes.MARK, p["body"])
        self.assertEqual(boxes.parse("old single box text")["body"], "old single box text")

    def test_review_shape_and_missed_items(self):
        _, r1, _ = self.go(sections())
        rv = r1["review"]
        self.assertEqual(set(rv), {"intro", "body", "conclusion", "time"})
        concl = {i["id"]: i for i in rv["conclusion"]["items"]}
        self.assertFalse(concl["way_forward"]["met"])      # "Reforms needed" is not a concrete way forward
        self.assertIn("concrete", concl["way_forward"]["message"])
        self.assertTrue({i["id"]: i for i in rv["intro"]["items"]}["frames_question"]["met"])
        self.assertNotIn("dimension_id", json.dumps(r1))   # ids still never reach the client

    def test_good_conclusion_is_recognised(self):
        _, r1, _ = self.go(sections(c=GOOD_CONC))
        concl = {i["id"]: i for i in r1["review"]["conclusion"]["items"]}
        self.assertTrue(concl["way_forward"]["met"])
        self.assertTrue(concl["balanced"]["met"])

    def test_empty_boxes_are_called_out_and_counted_as_missed(self):
        _, r1, _ = self.go(sections(i="", c=""))
        self.assertTrue(r1["review"]["intro"]["empty"])
        self.assertIn("empty", r1["review"]["intro"]["summary"])
        missed = [e for e in store.events_for(self.user["id"]) if e["dimension_id"].startswith("sec.intro") and e["event_type"] == "missed"]
        self.assertEqual(len(missed), 2)

    def test_time_review(self):
        _, r1, _ = self.go(sections(c=""), timing={"total": 250, "intro": 10, "body": 230, "conclusion": 0}, elapsed=250)
        t = r1["review"]["time"]
        self.assertEqual(t["over"], 70)
        self.assertTrue(any("Most of your time" in n for n in t["notes"]))
        self.assertTrue(any("Conclusion" in n and "only" in n for n in t["notes"]))

    def test_repeat_misses_become_a_habit_with_a_shape(self):
        for _ in range(2):
            self.go(sections())
        _, r1, _ = self.go(sections())
        wf = {i["id"]: i for i in r1["review"]["conclusion"]["items"]}["way_forward"]
        self.assertIn("habit", wf["repeat"])
        self.assertTrue(wf["shape"])
        habits = self.svc.profile(self.user["id"])["habits"]
        self.assertEqual(habits[0]["status"], "habit")

    def test_attempt2_fixes_are_reported_per_box(self):
        _, r1, r2 = self.go(sections(), added={"conclusion": GOOD_CONC})
        self.assertIn("Way forward", r2["boxes"]["conclusion"]["fixed"])
        fixed_events = [e for e in store.events_for(self.user["id"]) if e["dimension_id"] == "sec.conclusion.way_forward" and e["event_type"] == "recalled_prompted"]
        self.assertEqual(len(fixed_events), 1)   # fixed after being told: prompted, never independent

    def test_legacy_single_text_still_works(self):
        s = self.svc.start(self.user["id"], "gs2-fed-001")
        r = self.svc.attempt1(s["session_id"], DECODE, BODY, 90)
        self.assertTrue(r["can_continue"])
        self.assertEqual(r["review"]["intro"]["words"], 0)

    def test_oversize_and_empty_input(self):
        s = self.svc.start(self.user["id"], "gs2-fed-001")
        with self.assertRaises(ServiceError):
            self.svc.attempt1(s["session_id"], DECODE, sections("", "", ""), 5)
        r = self.svc.attempt1(s["session_id"], DECODE, sections("x" * 99999, BODY, ""), 5, {"total": "abc", "intro": -5})
        self.assertTrue(r["can_continue"])

    def test_verifier_rejects_unquoted_or_invented_claims(self):
        a = demo.demo_analyse(self.qm, DECODE, boxes.compose(sections()))
        a = schema.normalize_analysis(a)
        a["section_checks"]["conclusion"]["way_forward"] = {"met": True, "quote": "Centre must codify tenure and removal rules"}  # not in the box
        out = boxes.finalize(self.qm, a, boxes.compose(sections()), trust_sections=True)
        self.assertFalse(out["section_checks"]["conclusion"]["way_forward"]["met"])

    def test_schema_requires_checks_in_live_mode(self):
        a = demo.demo_analyse(self.qm, DECODE, boxes.compose(sections()))
        del a["section_checks"]
        self.assertTrue(schema.validate_analysis(a, self.qm, require_checks=True))
        self.assertFalse(schema.validate_analysis(a, self.qm))

    def test_map_can_override_expectations(self):
        raw = dict(self.qm.raw)
        raw["conclusion_expectations"] = [{"id": "x", "tier": "core", "label": "L", "missing": "m", "how": "h"}]
        from engine.maps import QuestionMap
        qm = QuestionMap(raw, "x.yaml", "")
        self.assertEqual([i["id"] for i in qm.section_items["conclusion"]], ["x"])
        self.assertEqual(len(qm.section_items["intro"]), 2)


class LiveModeTests(unittest.TestCase):
    """The live path, with the model replaced by a script: checks prompting, validation, retry and the verifier."""

    def setUp(self):
        if os.path.exists(store.DB_PATH):
            os.remove(store.DB_PATH)
        self.svc = Service()
        self.qm = self.svc.maps["gs2-fed-001"]
        self.user = self.svc.login("Live")

    def _reply(self, claim_quote):
        a = demo.demo_analyse(self.qm, DECODE, boxes.compose(sections()))
        a["section_checks"]["conclusion"]["way_forward"] = {"met": True, "quote": claim_quote}
        return json.dumps(a)

    def fake_call(self, replies):
        calls = []

        def call(system, blocks, max_tokens=0, temperature=0):
            calls.append((system, blocks))
            text = replies.pop(0) if "labelling engine" in system and replies else "not json"
            return {"text": text, "tokens_in": 10, "tokens_out": 5, "tokens_cached": 0, "latency_ms": 7, "model": "fake"}
        return call, calls

    def test_live_validation_retry_and_verifier(self):
        call, calls = self.fake_call(["garbage", self._reply("a quote that is nowhere in the conclusion box")])
        with mock.patch.object(llm, "is_live", return_value=True), mock.patch.object(llm, "call", call):
            a, meta = analyse.analyse(self.qm, DECODE, boxes.compose(sections()))
        self.assertEqual(meta["retries"], 1)
        self.assertFalse(a["section_checks"]["conclusion"]["way_forward"]["met"])   # invented quote rejected
        prompt = json.dumps(calls[0][1])
        self.assertIn("section_expectations", prompt)
        self.assertIn("[CONCLUSION]", prompt)
        self.assertTrue(all(p["section"] in ("intro", "body", "conclusion") for p in a["points"]))

    def test_live_failure_twice_records_nothing(self):
        call, _ = self.fake_call(["bad", "still bad"])
        with mock.patch.object(llm, "is_live", return_value=True), mock.patch.object(llm, "call", call):
            s = self.svc.start(self.user["id"], "gs2-fed-001")
            with self.assertRaises(ServiceError):
                self.svc.attempt1(s["session_id"], DECODE, sections(), 100)
        self.assertEqual(store.events_for(self.user["id"]), [])


class SyllabusAndNotesTests(unittest.TestCase):
    def setUp(self):
        if os.path.exists(store.DB_PATH):
            os.remove(store.DB_PATH)
        self.svc = Service()
        self.user = self.svc.login("Notes")

    def test_pyq_parsing_formats(self):
        rows = syllabus.parse_pyq_text("2019 | 15 | Discuss the role of NGOs in welfare delivery in India.\n"
                                       "2020 | Examine how the Lokpal strengthens transparency and accountability.\n"
                                       "1. Critically examine the working of e-governance in India.\nshort")
        self.assertEqual([r["year"] for r in rows], [2019, 2020, None])
        self.assertEqual(rows[0]["marks"], 15)
        csv_rows = syllabus.parse_pyq_text("year,marks,question\n2018,10,\"Discuss SHGs, their role, and limits in poverty reduction.\"")
        self.assertEqual(csv_rows[0]["question"], "Discuss SHGs, their role, and limits in poverty reduction.")

    def test_coverage_tags_pyqs_and_finds_gaps_in_notes(self):
        self.svc.add_pyqs(self.user["id"], "2019 | 15 | Discuss the role of NGOs and SHGs in welfare delivery.\n"
                          "2021 | 10 | Examine the Lokpal and Lokayukta as accountability institutions.\n"
                          "2022 | 15 | Critically examine social audit as a tool of accountability and transparency.")
        self.svc.add_note(self.user["id"], "Governance notes", "# Transparency\nRTI Act 2005 gives citizens the right to information. Citizen's charter and grievance redressal are covered here too.")
        cov = self.svc.coverage(self.user["id"])["clusters"][0]
        t = {x["id"]: x for x in cov["topics"]}
        self.assertEqual(t["governance.development_industry"]["pyq_count"], 1)
        ta = t["governance.transparency_accountability"]
        self.assertEqual(ta["pyq_count"], 2)
        self.assertIn(ta["notes"]["status"], ("thin", "covered"))
        self.assertEqual(t["governance.development_industry"]["notes"]["status"], "none")
        self.assertIn("accountability", ta["missing_terms"])   # in 2 PYQs, absent from the notes
        self.assertEqual(cov["pyq_total"], 3)

    def test_pyq_dedupe_and_delete(self):
        r = self.svc.add_pyqs(self.user["id"], "2019 | Discuss the role of NGOs in welfare delivery in India.")
        r2 = self.svc.add_pyqs(self.user["id"], "2019 | Discuss the role of NGOs in welfare delivery in India.")
        self.assertEqual((r["added"], r2["added"]), (1, 0))
        self.svc.delete_pyqs(self.user["id"])
        self.assertEqual(store.list_user_pyqs(self.user["id"]), [])
        with self.assertRaises(ServiceError):
            self.svc.add_pyqs(self.user["id"], "   ")

    def test_map_linked_to_pyq_is_practisable(self):
        q = self.svc.maps["gs2-fed-001"].question
        self.svc.add_pyqs(self.user["id"], f"2016 | {q}")
        cov = self.svc.coverage(self.user["id"])["clusters"][0]
        linked = [x for t in cov["topics"] for x in t["questions"] if x["map_id"] == "gs2-fed-001"] + \
                 [x for x in cov["untagged"] if x["map_id"] == "gs2-fed-001"]
        self.assertTrue(linked)

    def _docx(self, paragraphs):
        ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
        body = ""
        for style, text in paragraphs:
            ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
            body += f"<w:p>{ppr}<w:r><w:t>{text}</w:t></w:r></w:p>"
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("word/document.xml", f'<w:document {ns}><w:body>{body}</w:body></w:document>')
        return buf.getvalue()

    def test_upload_txt_docx_and_errors(self):
        b = lambda x: base64.b64encode(x).decode()
        r = self.svc.add_note_file(self.user["id"], "gov.txt", b("# Heading\nSome notes about governance and accountability.".encode()))
        self.assertEqual(r["title"], "gov")
        docx = self._docx([("Heading1", "E-governance"), (None, "Digital India, DigiLocker and UMANG are examples of e-governance."), ("", "")])
        r = self.svc.add_note_file(self.user["id"], "egov.docx", b(docx))
        note = store.list_notes(self.user["id"])[0]
        self.assertTrue(note["body"].startswith("# E-governance"))
        with self.assertRaises(ServiceError):
            self.svc.add_note_file(self.user["id"], "x.exe", b(b"abc" * 30))
        with self.assertRaises(ServiceError):
            self.svc.add_note_file(self.user["id"], "bad.docx", b(b"not a zip at all, definitely"))
        with self.assertRaises(ServiceError):
            self.svc.add_note_file(self.user["id"], "empty.txt", "")


class HttpBoxTests(unittest.TestCase):
    def test_http_three_box_flow_and_upload_route(self):
        import threading
        import urllib.request
        from http.server import ThreadingHTTPServer
        from app.server import make_handler
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(Service()))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{httpd.server_address[1]}"

        def req(path, body=None):
            data = None if body is None else json.dumps(body).encode()
            r = urllib.request.Request(base + path, data=data, headers={"Content-Type": "application/json"} if data else {})
            try:
                with urllib.request.urlopen(r) as resp:
                    return resp.status, json.loads(resp.read())
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read())
        try:
            _, u = req("/api/login", {"name": "HttpBox"})
            _, s = req("/api/start", {"user_id": u["id"], "question_id": "gs2-fed-001"})
            self.assertEqual([b["id"] for b in s["boxes"]], ["intro", "body", "conclusion"])
            code, r1 = req("/api/attempt1", {"session_id": s["session_id"], "decode_text": DECODE, "sections": sections(),
                                             "elapsed": 100, "timing": {"total": 100, "intro": 10, "body": 80, "conclusion": 10}})
            self.assertEqual(code, 200)
            self.assertIn("review", r1)
            code, r2 = req("/api/attempt2", {"session_id": s["session_id"], "added": {"conclusion": GOOD_CONC}, "elapsed": 30})
            self.assertEqual(code, 200)
            code, up = req("/api/notes/upload", {"user_id": u["id"], "filename": "n.txt", "data_b64": base64.b64encode(b"Governance notes on accountability and transparency.").decode()})
            self.assertEqual(code, 200)
            code, cov = req(f"/api/coverage?user_id={u['id']}")
            self.assertEqual(code, 200)
            self.assertEqual(cov["clusters"][0]["cluster"], "governance")
            code, _ = req("/api/notes/upload", {"user_id": u["id"], "filename": "n.txt"})
            self.assertEqual(code, 400)
        finally:
            httpd.shutdown()


if __name__ == "__main__":
    unittest.main()
