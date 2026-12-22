"""Opens public web pages for the agent and turns them into text and links.

Visitors and web pages influence which addresses are opened, so this refuses
anything that is not a normal page on the public internet.
"""
import gzip
import http.client
import ipaddress
import re
import socket
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urldefrag, urljoin, urlsplit

MAX_BYTES = 3_000_000
MAX_CHARS = 40_000
TIMEOUT = 15


class PageError(Exception):
    pass


def check_url(url):
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise PageError("bad address")
    if parts.scheme not in ("http", "https") or not parts.hostname or port not in (None, 80, 443) or parts.username:
        raise PageError("not a public web address")


def public_connect(address, *args, **kwargs):
    """Connect, then check where we really landed, before sending anything."""
    sock = socket.create_connection(address, *args, **kwargs)
    if not ipaddress.ip_address(sock.getpeername()[0].split("%")[0]).is_global:
        sock.close()
        raise PageError("not a public web address")
    return sock


class HTTP(http.client.HTTPConnection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = public_connect


class HTTPS(http.client.HTTPSConnection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = public_connect


class HTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, request):
        return self.do_open(HTTP, request)


class HTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, request):
        return self.do_open(HTTPS, request)


class Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), HTTPHandler, HTTPSHandler, Redirects)


class Reader(HTMLParser):
    SKIP = {"script", "style", "svg", "noscript", "template"}
    BLOCK = {"p", "li", "div", "tr", "td", "th", "br", "h1", "h2", "h3", "h4", "pre", "section", "title"}

    def __init__(self, base):
        super().__init__()
        self.base, self.text, self.links = base, [], {}
        self.title, self.skipping, self.in_title, self.link = "", 0, False, None

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skipping += 1
        elif tag == "title":
            self.in_title = not self.title
        elif tag == "a":
            href = dict(attrs).get("href")
            try:
                self.link = urldefrag(urljoin(self.base, href))[0] if href else None
            except ValueError:
                self.link = None
            if self.link and self.link.startswith("http"):
                self.links.setdefault(self.link, "")
            else:
                self.link = None
        if tag in self.BLOCK:
            self.text.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skipping = max(0, self.skipping - 1)
        elif tag == "title":
            self.in_title = False
        elif tag == "a":
            self.link = None
        if tag in self.BLOCK:
            self.text.append("\n")

    def handle_data(self, data):
        if self.skipping:
            return
        if self.in_title:
            self.title += data
            return
        self.text.append(data)
        if self.link:
            self.links[self.link] = (self.links[self.link] + " " + data.strip()).strip()[:80]


def open_page(url, max_chars=MAX_CHARS):
    """Return {url, title, text, links} or raise PageError."""
    check_url(url)
    request = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 (compatible; OAuthGuideBot/1.0)", "Accept": "text/html,text/plain,*/*;q=0.5"}
    )
    try:
        with opener.open(request, timeout=TIMEOUT) as reply:
            kind = reply.headers.get_content_type()
            if not (kind.startswith("text/") or kind == "application/xhtml+xml"):
                raise PageError("not a text page")
            data, final = reply.read(MAX_BYTES), reply.geturl()
            if reply.headers.get("Content-Encoding") == "gzip":
                data = gzip.decompress(data)
            text = data.decode(reply.headers.get_content_charset() or "utf-8", errors="replace")
    except PageError:
        raise
    except (OSError, ValueError, LookupError, EOFError, http.client.HTTPException) as error:
        raise PageError(getattr(error, "code", None) or "could not be opened")
    title, links = "", {}
    if kind in ("text/html", "application/xhtml+xml"):
        reader = Reader(final)
        reader.feed(text)
        title, links, text = " ".join(reader.title.split()), reader.links, "".join(reader.text)
    else:  # Some docs sites send Markdown to programs.
        heading = re.search(r"^# (.+)", text, re.M)
        title = heading[1].strip() if heading else ""
        for label, href in re.findall(r"\[([^\]\n]{1,200})\]\(([^)\s]+)\)", text):
            try:
                link = urldefrag(urljoin(final, href))[0]
            except ValueError:
                continue
            if link.startswith("http"):
                links.setdefault(link, label[:80])
    text = re.sub(r"[ \t\xa0]+", " ", text)
    text = re.sub(r"\s*\n\s*", "\n", text).strip()[:max_chars]
    if len(text) < 200:
        raise PageError("had no readable text")
    return {"url": final, "title": title or urlsplit(final).netloc, "text": text, "links": links}
