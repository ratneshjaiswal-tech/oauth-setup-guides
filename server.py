"""The website. Run: python server.py, then open http://127.0.0.1:8780"""
import json
import os
import re
import sys
import threading
import traceback
import uuid
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import anthropic

import agent
import render

ROOT = Path(__file__).parent
LIBRARY = ROOT / "guides" / "data"
GENERATED = ROOT / "guides" / "generated"
STATIC = {"style.css": "text/css", "home.js": "text/javascript", "guide.js": "text/javascript"}
# Each new guide costs money, so a public site needs a ceiling.
DAILY_LIMIT = int(os.environ.get("DAILY_LIMIT", "20"))
MAX_RUNNING = 2
# "python server.py --demo" shows the ready guides without the paid live research.
DEMO = "--demo" in sys.argv

lock = threading.Lock()
jobs = {}
started = {"day": None, "count": 0}


def load(folder):
    guides = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))]
    return {g["slug"]: g for g in guides}


def find(app):
    """Find an existing guide by name, or by a website such as slack.com."""
    host = re.sub(r"^(https?://)?(www\.)?", "", app.lower().strip()).split("/")[0]
    wanted = {agent.slugify(app), agent.slugify(host), agent.slugify(host.rsplit(".", 1)[0])}
    for guide in {**load(GENERATED), **load(LIBRARY)}.values():
        if guide["slug"] in wanted or wanted & set(guide.get("asked_as", [])):
            return guide
    return None


def explain(error):
    """Turn an error into something a visitor can act on."""
    if isinstance(error, agent.GuideError):
        return str(error)
    if isinstance(error, (anthropic.AuthenticationError, anthropic.PermissionDeniedError)):
        return "Live research is not set up on this server. The site owner needs to add a working API key."
    if isinstance(error, anthropic.RateLimitError):
        return "The agent is busy. Please try again in a few minutes."
    if isinstance(error, anthropic.APIConnectionError):
        return "The agent could not reach its AI service. Please try again."
    if isinstance(error, TypeError) and "authentication" in str(error).lower():
        return "Live research is not set up on this server. The site owner needs to add an API key."
    return "Something went wrong while writing this guide. Please try again."


def work(job, app):
    try:
        guide = agent.make_guide(app, job["log"].append)
        guide["asked_as"] = [agent.slugify(app)]
        if guide["slug"] not in load(LIBRARY):
            render.guide_page(guide)  # Fail here rather than when someone opens the link.
            GENERATED.mkdir(exist_ok=True)
            path = GENERATED / f"{guide['slug']}.json"
            path.write_text(json.dumps(guide, indent=2, ensure_ascii=False), encoding="utf-8")
        job.update(state="done", url=f"/guide/{guide['slug']}")
    except Exception as error:
        traceback.print_exc()
        job.update(state="failed", message=explain(error))


def start(app):
    """Return (job id, error message). A second request for the same app joins the first."""
    with lock:
        running = {k: j for k, j in jobs.items() if j["state"] == "running"}
        for key, job in running.items():
            if job["app"] == agent.slugify(app):
                return key, None
        if len(running) >= MAX_RUNNING:
            return None, "The agent is already writing other guides. Please try again in a few minutes."
        if started["day"] != date.today():
            started.update(day=date.today(), count=0)
        if started["count"] >= DAILY_LIMIT:
            return None, "The agent has reached today's limit. The guides below still work."
        started["count"] += 1
        key = uuid.uuid4().hex
        jobs[key] = {"app": agent.slugify(app), "state": "running", "log": []}
    threading.Thread(target=work, args=(jobs[key], app), daemon=True).start()
    return key, None


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, kind="text/html"):
        data = (json.dumps(body, ensure_ascii=False) if kind == "application/json" else body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_HEAD(self):  # Hosting services often check a site this way.
        self.do_GET()

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/":
            library = load(LIBRARY)
            made = [g for slug, g in load(GENERATED).items() if slug not in library]
            return self.reply(200, render.home_page(library.values(), made, DEMO))
        if path.startswith("/static/") and path[8:] in STATIC:
            return self.reply(200, (ROOT / "static" / path[8:]).read_text(encoding="utf-8"), STATIC[path[8:]])
        if path.startswith("/api/jobs/"):
            job = jobs.get(path[10:])
            if job:
                return self.reply(200, {**job, "log": list(job["log"])}, "application/json")
            return self.reply(404, {"message": "Unknown job"}, "application/json")
        match = re.fullmatch(r"/guide/([a-z0-9-]+)(\.json)?", path)
        guide = match and {**load(GENERATED), **load(LIBRARY)}.get(match[1])
        if guide and match[2]:
            return self.reply(200, guide, "application/json")
        if guide:
            return self.reply(200, render.guide_page(guide))
        return self.reply(404, render.missing_page())

    def do_POST(self):
        def answer(status, **body):
            self.reply(status, body, "application/json")

        size = self.headers.get("Content-Length", "")
        # Requiring JSON stops other websites from starting jobs with a plain form.
        is_json = self.headers.get("Content-Type", "").split(";")[0] == "application/json"
        if self.path != "/api/guides" or not is_json or not size.isdigit() or int(size) > 2000:
            self.close_connection = True
            return answer(400, message="That request was not valid.")
        try:
            app = json.loads(self.rfile.read(int(size)))["app"].strip()
        except (ValueError, KeyError, TypeError, AttributeError):
            return answer(400, message="Enter an app name or website.")
        if not agent.slugify(app) or len(app) > 80:
            return answer(400, message="Enter an app name or website, up to 80 characters.")
        guide = find(app)
        if guide:
            return answer(200, url=f"/guide/{guide['slug']}")
        if DEMO:
            return answer(503, message="We don't have a guide for this app, and live research is turned off in this demo.")
        key, problem = start(app)
        if problem:
            return answer(429, message=problem)
        return answer(202, job=key)


if __name__ == "__main__":
    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8780"))
    print(f"Open http://{host}:{port}")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
