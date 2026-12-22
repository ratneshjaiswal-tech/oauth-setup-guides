"""Tests that need no API key: stand-ins play the AI and the web. Run: python -m unittest"""
import io
import json
import os
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import agent
import render
import server
import web

PAGE = "To begin, open the developer portal and select Create app. Reviews usually take “five” business days."
URL = "https://docs.example.com/oauth"


def claim(text, quote=None, page="p1"):
    evidence = [{"page_id": page, "quote": quote}] if quote else []
    return {"text": text, "status": "source" if quote else "estimate", "evidence": evidence}


DRAFT = {
    "outcome": "guide",
    "name": "Example App",
    "lead": "Lead <script>alert(1)</script>",
    "facts": [
        {"label": "Difficulty", **claim("Easy")},
        {"label": "Provider review", **claim("Five days", 'Reviews usually take "five" business days')},
        {"label": "Customer approval", **claim("Invented", "Admins must always approve every app")},
    ],
    "alert": {"title": "Watch out", "items": [claim("Unopened page", "open the developer portal and", "p9")]},
    "choose": [claim("Too short to prove", "Create app")],
    "steps": [{"title": "Start", "body": ["Open it"], "status": "source",
               "evidence": [{"page_id": "p1", "quote": "open the developer portal and select Create app"}]}],
    "stuck": [{"see": "Error", "why": "Unknown", "do": "Retry", "evidence": []}],
    "message": {"title": "Message", "text": "Hi"},
    "roles": [{"agent": "Draft", "person": "Sign in"}],
    "unknown": ["The real wait"],
}


def pretend(draft=DRAFT, opens=True, identified=True):
    """Stand in for Gemini and the web. Returns the prompts Gemini was sent."""
    prompts = []

    def ask(system, prompt, schema, progress):
        prompts.append(prompt)
        if schema is agent.SCHEMA:
            return json.loads(json.dumps(draft))
        first = len(prompts) == 1
        return {"app_name": "Example", "identified": identified, "done": not first, "urls": [URL, URL + "/", "https://broken.example.com/"] if first else []}

    def open_page(url, max_chars=0):
        if not opens or "broken" in url or url == agent.COMPOSIO:
            raise web.PageError("404")
        return {"url": url, "title": "Docs <b>", "text": PAGE, "links": {URL + "/scopes": "Scopes", "https://docs.example.com/jobs": "Careers"}}

    return prompts, mock.patch.multiple(agent, ask=ask), mock.patch.object(web, "open_page", open_page)


class AgentTests(unittest.TestCase):
    def make(self, log=None, **kwargs):
        self.prompts, ai, pages = pretend(**kwargs)
        with ai, pages:
            return agent.make_guide("Example", log.append if log is not None else print_nothing)

    def test_only_statements_with_a_real_quote_keep_the_source_label(self):
        log = []
        guide = self.make(log)
        self.assertEqual([f["status"] for f in guide["facts"]], ["estimate", "source", "unconfirmed"])
        self.assertEqual(guide["alert"]["items"][0]["status"], "unconfirmed")
        self.assertEqual(guide["choose"][0]["status"], "unconfirmed")
        self.assertEqual(guide["steps"][0]["src"], ["p1"])
        self.assertEqual(guide["generated"], {"pages_read": 1, "claimed": 5, "matched": 2})
        self.assertEqual(guide["sources"], {"p1": ["Docs <b>", URL]})
        self.assertEqual(log.count(f"Reading: {URL}"), 1)
        self.assertNotIn(f"Reading: {URL}/", log)  # The same page twice.

    def test_agent_sees_links_and_failures_from_the_last_round(self):
        self.make()
        self.assertIn(URL + "/scopes | Scopes", self.prompts[1])
        self.assertIn("too early to stop", self.prompts[1])
        self.assertNotIn("Careers", self.prompts[1])
        self.assertIn("https://broken.example.com/ (404)", self.prompts[1])

    def test_composio_list_keeps_only_this_app(self):
        text = "# Apps\nIntro\n| [Slack](/slack) |\n## Your own app\n| [Zoom](/zoom) |"
        self.assertEqual(agent.shorten(text, "Zoom"), "# Apps\nIntro\n## Your own app\n| [Zoom](/zoom) |")

    def test_page_escapes_agent_text(self):
        page = render.guide_page(self.make())
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("Docs <b>", page)
        self.assertIn("2 of 5 sourced statements", page)

    def test_dead_ends_give_a_clear_message(self):
        for kwargs, message in (
            ({"opens": False}, "could not open any pages"),
            ({"identified": False}, "could not tell which app"),
            ({"draft": {**DRAFT, "outcome": "no_oauth", "lead": "Use an API key."}}, "Use an API key"),
        ):
            with self.assertRaisesRegex(agent.GuideError, message):
                self.make(**kwargs)


class GeminiTests(unittest.TestCase):
    def ask(self, *replies, key="test"):
        calls = []

        def urlopen(request, timeout):
            calls.append(request)
            reply = replies[len(calls) - 1]
            if isinstance(reply, int):
                raise urllib.error.HTTPError(request.full_url, reply, "", {}, io.BytesIO(b"{}"))
            return io.BytesIO(json.dumps(reply).encode())

        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": key}), mock.patch.dict(agent.resting, clear=True), mock.patch.object(agent.time, "sleep"), \
                mock.patch.object(agent.urllib.request, "urlopen", urlopen), mock.patch("builtins.print"):
            try:
                return agent.ask("rules", "question", agent.CHOICE, print_nothing), calls
            except agent.GuideError as error:
                return str(error), calls

    def test_answers_retries_and_errors(self):
        good = {"candidates": [{"finishReason": "STOP", "content": {"parts": [
            {"text": "thinking", "thought": True}, {"text": '{"a": '}, {"text": "1}"}]}}]}
        answer, calls = self.ask(503, good)
        self.assertEqual((answer, len(calls)), ({"a": 1}, 2))
        self.assertNotEqual(calls[0].full_url, calls[1].full_url)  # A busy model hands over to the next.
        self.assertIn("LOW", calls[0].data.decode())  # Choosing pages needs little thinking.
        self.assertNotIn("test", calls[0].full_url)  # The key stays out of the address.
        self.assertEqual(calls[0].get_header("X-goog-api-key"), "test")
        self.assertIn("limit is used up", self.ask(*[429] * 4 * len(agent.CHOOSERS))[0])
        self.assertIn("too busy", self.ask(*([429] + [503] * (len(agent.CHOOSERS) - 1)) * 4)[0])
        self.assertIn("check the Gemini API key", self.ask(400)[0])
        self.assertIn("incomplete", self.ask({"candidates": [{"finishReason": "MAX_TOKENS"}]})[0])
        self.assertIn("incomplete", self.ask({"promptFeedback": {}})[0])
        self.assertEqual(self.ask(key="")[1], [])


    def test_a_silent_model_is_tried_last_next_time(self):
        with mock.patch.dict(agent.resting, clear=True):
            agent.resting[agent.WRITERS[0]] = agent.time.time() + 60
            self.assertEqual(agent.by_readiness(agent.WRITERS), agent.WRITERS[1:] + agent.WRITERS[:1])


class WebTests(unittest.TestCase):
    def test_private_addresses_are_refused(self):
        site = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        self.addCleanup(site.server_close)
        for url in ("file:///etc/passwd", "ftp://example.com/", f"http://127.0.0.1:{site.server_port}/", "http://a:b@example.com/",
                    "http://[bad", "javascript:alert(1)", ""):
            with self.assertRaises(web.PageError, msg=url):
                web.open_page(url)
        with self.assertRaisesRegex(web.PageError, "public"):
            web.public_connect(("127.0.0.1", site.server_port), timeout=5)

    def test_reader_keeps_text_and_links(self):
        reader = web.Reader("https://example.com/docs/")
        reader.feed("<title>Docs</title><script>bad()</script><p>Hello <a href='../oauth#x'>OAuth <b>apps</b></a></p><a href='mailto:x'>m</a>")
        self.assertEqual((reader.title, reader.links), ("Docs", {"https://example.com/oauth": "OAuth apps"}))
        self.assertNotIn("bad()", "".join(reader.text))


def print_nothing(line):
    pass


class SiteTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        _, ai, pages = pretend()
        for patch in (ai, pages, mock.patch.object(server, "GENERATED", Path(folder.name)),
                      mock.patch.object(server, "DAILY_LIMIT", 20), mock.patch.object(server.Handler, "log_message")):
            patch.start()
            self.addCleanup(patch.stop)
        server.jobs.clear()
        server.started.update(day=None, count=0)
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
        self.assertEqual(slugs, ["calendly", "dropbox", "github", "gmail", "linkedin", "notion", "slack", "spotify", "trello", "zoom"])
        for slug in slugs:
            self.assertEqual(self.call(f"/guide/{slug}")[0], 200)
            self.assertIn(f"/guide/{slug}", self.call("/")[1])

    def test_a_cleared_guide_offers_to_write_it_again(self):
        status, page = self.call("/guide/monday-com")[:2]
        self.assertEqual(status, 404)
        self.assertIn('href="/?app=monday-com"', page)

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
        self.assertIn("only opens the guides below", self.call("/")[1])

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
