"""Local web server (standard library only). Binds to 127.0.0.1: it is a single-user prototype with no
authentication, so it must never be exposed to a network. All logic lives in engine/service.py."""
from __future__ import annotations

import json
import mimetypes
import os
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine.service import Service, ServiceError  # noqa: E402

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
MAX_BODY = 600_000
MAX_UPLOAD_BODY = 9_000_000  # base64 of a 6 MB file


def make_handler(svc: Service):
    class Handler(BaseHTTPRequestHandler):
        server_version = "MainsBrainstorm/0.1"

        # -- helpers --
        def _send(self, code: int, body: bytes, ctype: str):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code: int, obj):
            self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def _body(self, limit: int = MAX_BODY) -> dict:
            n = int(self.headers.get("Content-Length") or 0)
            if n > limit:
                raise ServiceError("Request too large.", 413)
            if n == 0:
                return {}
            try:
                data = json.loads(self.rfile.read(n))
            except ValueError:
                raise ServiceError("Body must be JSON.")
            if not isinstance(data, dict):
                raise ServiceError("Body must be a JSON object.")
            return data

        def log_message(self, fmt, *args):  # keep the terminal readable: only API errors are printed below
            pass

        # -- routing --
        def do_GET(self):
            url = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            try:
                if url.path == "/api/status":
                    return self._json(200, svc.status())
                if url.path == "/api/knowledge":
                    return self._json(200, svc.knowledge(int(q.get("user_id", 0))))
                if url.path == "/api/questions":
                    return self._json(200, svc.questions(int(q.get("user_id", 0))))
                if url.path == "/api/coverage":
                    return self._json(200, svc.coverage(int(q.get("user_id", 0))))
                if url.path == "/api/profile":
                    return self._json(200, svc.profile(int(q.get("user_id", 0))))
                if url.path.startswith("/api/"):
                    return self._json(404, {"error": "Not found"})
                return self._static(url.path)
            except ServiceError as e:
                self._json(e.status, {"error": str(e)})
            except (ValueError, TypeError):
                self._json(400, {"error": "Bad request."})
            except Exception:
                traceback.print_exc()
                self._json(500, {"error": "Something went wrong on the server. Check the terminal."})

        def do_POST(self):
            path = urlparse(self.path).path
            try:
                b = self._body(MAX_UPLOAD_BODY if path == "/api/notes/upload" else MAX_BODY)
                if path == "/api/login":
                    return self._json(200, svc.login(b.get("name")))
                if path == "/api/notes":
                    svc.add_note(int(b["user_id"]), b.get("title"), b.get("body"))
                    return self._json(200, {"ok": True})
                if path == "/api/notes/upload":
                    return self._json(200, svc.add_note_file(int(b["user_id"]), b.get("filename"), b.get("data_b64"), b.get("title")))
                if path == "/api/pyqs":
                    return self._json(200, svc.add_pyqs(int(b["user_id"]), b.get("text")))
                if path == "/api/pyqs/delete":
                    svc.delete_pyqs(int(b["user_id"]), b.get("pyq_id"))
                    return self._json(200, {"ok": True})
                if path == "/api/notes/delete":
                    from engine import store
                    store.delete_note(int(b["user_id"]), int(b["note_id"]))
                    return self._json(200, {"ok": True})
                if path == "/api/topic":
                    svc.set_topic(int(b["user_id"]), b.get("topic"), b.get("level"))
                    return self._json(200, {"ok": True})
                if path == "/api/start":
                    return self._json(200, svc.start(int(b["user_id"]), b.get("question_id")))
                if path == "/api/attempt1":
                    return self._json(200, svc.attempt1(b.get("session_id"), b.get("decode_text"),
                                                              b.get("sections", b.get("text")), b.get("elapsed"), b.get("timing")))
                if path == "/api/attempt2":
                    return self._json(200, svc.attempt2(b.get("session_id"), b.get("added", b.get("added_text")),
                                                              b.get("elapsed"), b.get("timing")))
                if path == "/api/self_report":
                    svc.self_report(b.get("session_id"), b.get("answers"))
                    return self._json(200, {"ok": True})
                return self._json(404, {"error": "Not found"})
            except ServiceError as e:
                self._json(e.status, {"error": str(e)})
            except (KeyError, ValueError, TypeError):
                self._json(400, {"error": "Bad request."})
            except Exception:
                traceback.print_exc()
                self._json(500, {"error": "Something went wrong on the server. Check the terminal."})

        def _static(self, path: str):
            rel = "index.html" if path in ("/", "") else path.lstrip("/")
            full = os.path.normpath(os.path.join(STATIC, rel))
            if os.path.commonpath([full, STATIC]) != STATIC or not os.path.isfile(full):
                return self._send(404, b"Not found", "text/plain")
            ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
            with open(full, "rb") as f:
                self._send(200, f.read(), ctype + ("; charset=utf-8" if ctype.startswith("text/") else ""))

    return Handler


def serve(host: str = "127.0.0.1", port: int = 8000):
    svc = Service()
    httpd = ThreadingHTTPServer((host, port), make_handler(svc))
    st = svc.status()
    print(f"\n  Mains Brainstorm Engine → http://{host}:{port}")
    print(f"  Mode: {'LIVE (' + st['model'] + ')' if st['live'] else 'DEMO (no ANTHROPIC_API_KEY — keyword matching, not real evaluation)'}")
    print(f"  Question maps loaded: {st['questions']}")
    for err in st["map_errors"]:
        print(f"  ! map problem: {err}")
    print("  Ctrl+C to stop.\n")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n  Stopped.")
    return httpd
