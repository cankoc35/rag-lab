"""Serve the RAG demo on the local machine."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from threading import Lock, Thread
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from ui.recordings import POLICIES, RECORDINGS, export_recordings, questions, read_recording


STATIC = Path(__file__).with_name("static")
FILES = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
         "/app.js": ("app.js", "text/javascript")}


class DemoHandler(BaseHTTPRequestHandler):
    def reply(self, payload, status=200, content_type="application/json"):
        body = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def local_request(self):
        # A web page on another origin must not be able to spend this user's API credit.
        hosts = {"localhost:8000", "127.0.0.1:8000"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (not origin or origin in {f"http://{host}" for host in hosts})

    def do_GET(self):
        if not self.local_request():
            return self.reply({"error": "Use the localhost demo URL."}, 403)
        target = urlsplit(self.path)
        params = {key: values[0] for key, values in parse_qs(target.query).items()}
        if target.path in FILES:
            name, content_type = FILES[target.path]
            return self.reply((STATIC / name).read_bytes(), content_type=content_type)
        if target.path == "/api/questions":
            return self.reply({"questions": list(self.server.catalog.values()), "live": self.server.live})
        if target.path == "/api/recorded":
            qid, workflow = params.get("question_id"), params.get("workflow")
            if qid not in self.server.catalog or workflow not in POLICIES:
                return self.reply({"error": "Select a benchmark question and a workflow."}, 400)
            try:
                return self.reply(read_recording(qid, workflow))
            except FileNotFoundError:
                return self.reply({"error": "This recording is missing. Export the saved traces first."}, 404)
        if target.path == "/api/live":
            job = self.server.job
            if job is None or params.get("id") != job["id"]:
                return self.reply({"error": "Live run not found."}, 404)
            from ui.live import live_trace
            with self.server.lock:
                state = dict(job)
            try:
                trace = live_trace(state)
            except Exception as exc:
                print(f"Live trace read failed: {type(exc).__name__}", flush=True)
                trace = None
            error = state.get("error")
            if state["done"] and trace is None and not error:
                error = "The run finished without an available trace."
            return self.reply({"running": not state["done"], "trace": trace, "error": error})
        return self.reply({"error": "Page not found."}, 404)

    def do_POST(self):
        if not self.local_request():
            return self.reply({"error": "Use the localhost demo URL."}, 403)
        if self.path != "/api/live":
            return self.reply({"error": "Page not found."}, 404)
        if not self.server.live:
            return self.reply({"error": "Live mode is disabled."}, 403)
        if not os.environ.get("OPENAI_API_KEY", "").strip():
            return self.reply({"error": "Set OPENAI_API_KEY in .env and start the Live server again."}, 503)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if self.headers.get_content_type() != "application/json" or not 0 < size <= 32000:
                raise ValueError
            payload = json.loads(self.rfile.read(size))
            question, workflow = payload["question"].strip(), payload["workflow"]
            if not 0 < len(question) <= 4000 or workflow not in POLICIES:
                raise ValueError
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.reply({"error": "Enter a question of 1–4,000 characters and select a workflow."}, 400)

        selected_id = payload.get("question_id")
        item = self.server.catalog.get(selected_id) if isinstance(selected_id, str) else None
        qid = item["id"] if item is not None and item["text"] == question else None
        with self.server.lock:
            if self.server.job and not self.server.job["done"]:
                return self.reply({"error": "A live question is already running."}, 409)
            job = {"id": f"demo-{uuid4()}", "question": question, "workflow": workflow, "done": False}
            self.server.job = job
        Thread(target=self.run_live, args=(job, qid), daemon=True).start()
        self.reply({"id": job["id"]}, 202)

    def run_live(self, job, question_id):
        from ui.live import run_question

        try:
            run_question(job, question_id)
        except Exception as exc:
            print(f"Live run failed ({job['workflow']}): {type(exc).__name__}", flush=True)
            with self.server.lock:
                job["error"] = f"Live run failed ({type(exc).__name__}). Check the terminal and API access."
        finally:
            with self.server.lock:
                job["done"] = True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--export-recordings", action="store_true", help="Export the benchmark's saved PostgreSQL traces.")
    options.add_argument("--live", action="store_true", help="Enable paid live runs alongside offline replay.")
    args = parser.parse_args()
    if args.export_recordings:
        export_recordings()
        return
    catalog = {item["id"]: item for item in questions()}
    if not RECORDINGS.is_dir():
        print("Recordings are missing. Run the export command in ui/README.md.", flush=True)
    with ThreadingHTTPServer(("127.0.0.1", 8000), DemoHandler) as server:
        server.catalog = catalog
        server.live = args.live
        server.job = None
        server.lock = Lock()
        print("RAG Workflow Lab demo: http://localhost:8000", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
