"""Tests that need no API key: a stand-in client plays the AI. Run: python -m unittest"""
import copy
import json
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace as NS

import agent
import render
import server

PAGE = "To begin, open the developer portal and select Create app. Reviews usually take “five” business days."
URL = "https://docs.example.com/oauth"


def claim(text, quote=None, source="docs"):
    evidence = [{"source_id": source, "quote": quote}] if quote else []
    return {"text": text, "status": "source" if quote else "estimate", "evidence": evidence}


DRAFT = {
    "outcome": "guide",
    "name": "Example App",
    "lead": "Lead <script>alert(1)</script>",
    "sources": [
        {"id": "docs", "label": "Docs", "url": URL + "/"},
        {"id": "unopened", "label": "Never opened", "url": "https://other.example.com/x"},
        {"id": "bad", "label": "Bad", "url": "javascript:alert(1)"},
    ],
    "facts": [
        {"label": "Difficulty", **claim("Easy")},
        {"label": "Provider review", **claim("Five days", 'Reviews usually take "five" business days')},
        {"label": "Customer approval", **claim("Invented", "Admins must always approve every app")},
    ],
    "alert": {"title": "Watch out", "items": [claim("Unopened page", "open the developer portal and", "unopened")]},
    "choose": [claim("Too short to prove", "Create app")],
    "steps": [{"title": "Start", "body": ["Open it"], "status": "source",
               "evidence": [{"source_id": "docs", "quote": "open the developer portal and select Create app"}]}],
    "stuck": [{"see": "Error", "why": "Unknown", "do": "Retry", "evidence": []}],
    "message": {"title": "Message", "text": "Hi"},
    "roles": [{"agent": "Draft", "person": "Sign in"}],
    "unknown": ["The real wait"],
}


class FakeStream:
    def __init__(self, message):
        self.message = message

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def __iter__(self):
        return iter([NS(type="content_block_stop", content_block=b) for b in self.message.content])

    def get_final_message(self):
        return self.message


def fake_client(draft=DRAFT, opened=True):
    fetched = NS(type="web_fetch_result", url=URL, content=NS(source=NS(type="text", data=PAGE)))
    failed = NS(type="web_fetch_tool_result_error", error_code="url_not_accessible")
    replies = [
        NS(stop_reason="pause_turn", content=[
            NS(type="server_tool_use", name="web_search", input={"query": "example oauth"}),
            NS(type="server_tool_use", name="web_fetch", input={"url": URL}),
            NS(type="web_fetch_tool_result", content=fetched if opened else failed),
        ]),
        NS(stop_reason="end_turn", content=[NS(type="text", text="notes")]),
        NS(stop_reason="end_turn", content=[NS(type="text", text=json.dumps(draft))]),
    ]
    calls = []

    def stream(**request):
        calls.append(copy.copy(request))
        return FakeStream(replies.pop(0))

    return NS(beta=NS(messages=NS(stream=stream)), calls=calls)


class AgentTests(unittest.TestCase):
    def test_only_statements_with_a_real_quote_keep_the_source_label(self):
        log, client = [], fake_client()
        guide = agent.make_guide("Example", log.append, client)
        self.assertEqual([f["status"] for f in guide["facts"]], ["estimate", "source", "unconfirmed"])
        self.assertEqual(guide["alert"]["items"][0]["status"], "unconfirmed")
        self.assertEqual(guide["choose"][0]["status"], "unconfirmed")
        self.assertEqual(guide["steps"][0]["src"], ["docs"])
        self.assertEqual(guide["generated"], {"pages_read": 1, "claimed": 5, "matched": 2})
        self.assertEqual(list(guide["sources"]), ["docs"])
        self.assertIn(f"Reading: {URL}", log)
        self.assertEqual(len(client.calls), 3)  # It resumed after the pause.

    def test_page_escapes_agent_text(self):
        page = render.guide_page(agent.make_guide("Example", print_nothing, fake_client()))
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("javascript:", page)
        self.assertIn("2 of 5 sourced statements", page)

    def test_no_pages_or_no_oauth_gives_a_clear_message(self):
        with self.assertRaisesRegex(agent.GuideError, "could not open any pages"):
            agent.make_guide("Example", print_nothing, fake_client(opened=False))
        draft = {**DRAFT, "outcome": "no_oauth", "lead": "Use an API key."}
        with self.assertRaisesRegex(agent.GuideError, "Use an API key"):
            agent.make_guide("Example", print_nothing, fake_client(draft))


def print_nothing(line):
    pass


class SiteTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        saved = server.GENERATED, agent.make_guide, server.DAILY_LIMIT
        self.addCleanup(lambda: (setattr(server, "GENERATED", saved[0]), setattr(agent, "make_guide", saved[1]),
                                 setattr(server, "DAILY_LIMIT", saved[2])))
        server.GENERATED = Path(folder.name)
        server.jobs.clear()
        server.started.update(day=None, count=0)
        real = saved[1]
        agent.make_guide = lambda app, progress: real(app, progress, fake_client())
        site = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        self.base = f"http://127.0.0.1:{site.server_port}"
        threading.Thread(target=site.serve_forever, daemon=True).start()
        self.addCleanup(site.server_close)
        self.addCleanup(site.shutdown)

    def call(self, path, body=None, kind="application/json"):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.base + path, data, {"Content-Type": kind} if data else {})
        try:
            with urllib.request.urlopen(request, timeout=10) as res:
                return res.status, res.read().decode()
        except urllib.error.HTTPError as error:
            with error:
                return error.code, error.read().decode()

    def test_every_reviewed_guide_opens(self):
        slugs = list(server.load(server.LIBRARY))
        self.assertEqual(slugs, ["github", "gmail", "linkedin", "slack", "zoom"])
        for slug in slugs:
            self.assertEqual(self.call(f"/guide/{slug}")[0], 200)
            self.assertIn(f"/guide/{slug}", self.call("/")[1])

    def test_known_app_opens_without_using_the_agent(self):
        for name in ("Slack", "slack.com", "https://www.slack.com/intl", " GITHUB "):
            status, body = self.call("/api/guides", {"app": name})
            self.assertEqual((status, "url" in json.loads(body)), (200, True), name)
        self.assertEqual(server.jobs, {})

    def test_new_app_is_written_saved_and_reused(self):
        status, body = self.call("/api/guides", {"app": "example.io"})
        self.assertEqual(status, 202)
        job = json.loads(body)["job"]
        for _ in range(100):
            data = json.loads(self.call(f"/api/jobs/{job}")[1])
            if data["state"] != "running":
                break
            time.sleep(0.05)
        self.assertEqual((data["state"], data.get("url")), ("done", "/guide/example-app"))
        self.assertIn("Nobody has reviewed it", self.call(data["url"])[1])
        self.assertEqual(json.loads(self.call(data["url"] + ".json")[1])["name"], "Example App")
        self.assertEqual(json.loads(self.call("/api/guides", {"app": "example.io"})[1])["url"], data["url"])

    def test_demo_never_starts_the_agent(self):
        server.DEMO = True
        self.addCleanup(setattr, server, "DEMO", False)
        self.assertEqual(self.call("/api/guides", {"app": "New"})[0], 503)
        self.assertEqual(server.jobs, {})
        self.assertEqual(self.call("/api/guides", {"app": "zoom.us"})[0], 200)
        self.assertIn("turned off in this demo", self.call("/")[1])

    def test_bad_requests_and_the_daily_limit(self):
        for body in ({"app": ""}, {"app": "x" * 81}, {"app": 5}, {}, []):
            self.assertEqual(self.call("/api/guides", body)[0], 400, body)
        self.assertEqual(self.call("/api/guides", {"app": "New"}, "text/plain")[0], 400)
        for path in ("/guide/none", "/static/../server.py", "/guide/../agent"):
            self.assertEqual(self.call(path)[0], 404, path)
        server.DAILY_LIMIT = 0
        self.assertEqual(self.call("/api/guides", {"app": "New"})[0], 429)


if __name__ == "__main__":
    unittest.main()
